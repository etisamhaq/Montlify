from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db import models
from django.db.models import Count, Q, F
from django.utils import timezone
from django.shortcuts import get_object_or_404

from .models import Category, Post, Reply, PostLike, ReplyLike, Bookmark
from .serializers import (
    CategorySerializer, PostListSerializer, PostDetailSerializer,
    CreatePostSerializer, UpdatePostSerializer, ReplySerializer,
    CreateReplySerializer, LeaderboardSerializer,
)
from .permissions import IsAuthorOrReadOnly, IsPostAuthor
from .filters import PostFilter


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50


# ─── Categories ─────────────────────────────────────────

class CategoryListView(generics.ListAPIView):
    """List all active categories with post counts."""
    permission_classes = [permissions.AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None  # Categories are a small fixed list; no pagination needed

    def get_queryset(self):
        return Category.objects.filter(is_active=True).annotate(
            post_count=Count('posts', filter=Q(posts__is_deleted=False))
        ).order_by('order')


# ─── Posts ───────────────────────────────────────────────

class PostListView(generics.ListAPIView):
    """List posts with filtering, sorting, and pagination."""
    permission_classes = [permissions.AllowAny]
    serializer_class = PostListSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        queryset = Post.objects.filter(
            is_deleted=False
        ).select_related('author', 'category')

        # Filter by category slug
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category__slug=category)

        # Filter by tag
        tag = self.request.query_params.get('tag')
        if tag:
            queryset = queryset.filter(tags__contains=[tag])

        # Search
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(content__icontains=search)
            )

        # Sort
        sort = self.request.query_params.get('sort', 'latest')
        if sort == 'popular':
            queryset = queryset.order_by('-is_pinned', '-likes_count', '-created_at')
        elif sort == 'unanswered':
            queryset = queryset.filter(replies_count=0).order_by('-created_at')
        elif sort == 'most-viewed':
            queryset = queryset.order_by('-is_pinned', '-views_count', '-created_at')
        else:
            queryset = queryset.order_by('-is_pinned', '-created_at')

        return queryset


class PostCreateView(generics.CreateAPIView):
    """Create a new post (authenticated users only)."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CreatePostSerializer


class PostDetailView(generics.RetrieveAPIView):
    """Get a single post with all replies."""
    permission_classes = [permissions.AllowAny]
    serializer_class = PostDetailSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return Post.objects.filter(
            is_deleted=False
        ).select_related('author', 'category')

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # Increment view count
        Post.objects.filter(pk=instance.pk).update(views_count=F('views_count') + 1)
        instance.refresh_from_db()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class PostUpdateView(generics.UpdateAPIView):
    """Update own post."""
    permission_classes = [permissions.IsAuthenticated, IsAuthorOrReadOnly]
    serializer_class = UpdatePostSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return Post.objects.filter(is_deleted=False)


class PostDeleteView(APIView):
    """Soft-delete a post (author or admin)."""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, slug):
        post = get_object_or_404(Post, slug=slug, is_deleted=False)
        if post.author != request.user and not request.user.is_staff:
            return Response(
                {'error': 'You do not have permission to delete this post.'},
                status=status.HTTP_403_FORBIDDEN
            )
        post.is_deleted = True
        post.save(update_fields=['is_deleted'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostLikeToggleView(APIView):
    """Toggle like on a post."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, slug):
        post = get_object_or_404(Post, slug=slug, is_deleted=False)
        like, created = PostLike.objects.get_or_create(user=request.user, post=post)
        if not created:
            like.delete()
            post.likes_count = max(0, post.likes_count - 1)
            post.save(update_fields=['likes_count'])
            return Response({'liked': False, 'likes_count': post.likes_count})
        post.likes_count = post.post_likes.count()
        post.save(update_fields=['likes_count'])
        return Response({'liked': True, 'likes_count': post.likes_count})


class PostBookmarkToggleView(APIView):
    """Toggle bookmark on a post."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, slug):
        post = get_object_or_404(Post, slug=slug, is_deleted=False)
        bookmark, created = Bookmark.objects.get_or_create(
            user=request.user, post=post
        )
        if not created:
            bookmark.delete()
            return Response({'bookmarked': False})
        return Response({'bookmarked': True})


# ─── Replies ─────────────────────────────────────────────

class ReplyCreateView(generics.CreateAPIView):
    """Create a reply on a post."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CreateReplySerializer

    def perform_create(self, serializer):
        post = get_object_or_404(Post, slug=self.kwargs['slug'], is_deleted=False)
        if post.is_locked:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("This post is locked and cannot receive new replies.")
        reply = serializer.save(author=self.request.user, post=post)
        # Update post reply count
        post.replies_count = post.replies.filter(is_deleted=False).count()
        post.save(update_fields=['replies_count'])


class ReplyUpdateView(generics.UpdateAPIView):
    """Update own reply."""
    permission_classes = [permissions.IsAuthenticated, IsAuthorOrReadOnly]
    serializer_class = CreateReplySerializer
    lookup_field = 'pk'

    def get_queryset(self):
        return Reply.objects.filter(is_deleted=False)


class ReplyDeleteView(APIView):
    """Soft-delete a reply (author or admin)."""
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, pk):
        reply = get_object_or_404(Reply, pk=pk, is_deleted=False)
        if reply.author != request.user and not request.user.is_staff:
            return Response(
                {'error': 'You do not have permission to delete this reply.'},
                status=status.HTTP_403_FORBIDDEN
            )
        reply.is_deleted = True
        reply.save(update_fields=['is_deleted'])
        # Update post reply count
        reply.post.replies_count = reply.post.replies.filter(is_deleted=False).count()
        reply.post.save(update_fields=['replies_count'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReplyLikeToggleView(APIView):
    """Toggle like on a reply."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        reply = get_object_or_404(Reply, pk=pk, is_deleted=False)
        like, created = ReplyLike.objects.get_or_create(
            user=request.user, reply=reply
        )
        if not created:
            like.delete()
            reply.likes_count = max(0, reply.likes_count - 1)
            reply.save(update_fields=['likes_count'])
            return Response({'liked': False, 'likes_count': reply.likes_count})
        reply.likes_count = reply.reply_likes.count()
        reply.save(update_fields=['likes_count'])
        return Response({'liked': True, 'likes_count': reply.likes_count})


class MarkSolutionView(APIView):
    """Mark/unmark a reply as solution (only post author can do this)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        reply = get_object_or_404(Reply, pk=pk, is_deleted=False)
        post = reply.post

        if post.author != request.user and not request.user.is_staff:
            return Response(
                {'error': 'Only the post author can mark a solution.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Toggle solution status
        if reply.is_solution:
            reply.is_solution = False
            reply.save(update_fields=['is_solution'])
            return Response({'is_solution': False})

        # Unmark any existing solution on this post
        Reply.objects.filter(post=post, is_solution=True).update(is_solution=False)
        reply.is_solution = True
        reply.save(update_fields=['is_solution'])
        return Response({'is_solution': True})


# ─── User-specific views ────────────────────────────────

class MyPostsView(generics.ListAPIView):
    """List the authenticated user's posts."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PostListSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        return Post.objects.filter(
            author=self.request.user, is_deleted=False
        ).select_related('author', 'category').order_by('-created_at')


class MyBookmarksView(generics.ListAPIView):
    """List the authenticated user's bookmarked posts."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PostListSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        bookmarked_ids = Bookmark.objects.filter(
            user=self.request.user
        ).values_list('post_id', flat=True)
        return Post.objects.filter(
            id__in=bookmarked_ids, is_deleted=False
        ).select_related('author', 'category').order_by('-created_at')


# ─── Community Stats & Leaderboard ─────────────────────

class CommunityStatsView(APIView):
    """Public community statistics."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from accounts.models import User

        total_posts = Post.objects.filter(is_deleted=False).count()
        total_replies = Reply.objects.filter(is_deleted=False).count()
        total_members = User.objects.filter(is_active=True).count()

        today = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        posts_today = Post.objects.filter(
            is_deleted=False, created_at__gte=today
        ).count()

        # Recent active users in community
        active_authors = Post.objects.filter(
            is_deleted=False,
            created_at__gte=timezone.now() - timezone.timedelta(days=7)
        ).values('author').distinct().count()

        return Response({
            'total_posts': total_posts,
            'total_replies': total_replies,
            'total_members': total_members,
            'posts_today': posts_today,
            'active_this_week': active_authors,
        })


class LeaderboardView(APIView):
    """Top community contributors."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from accounts.models import User

        # Get users with most community activity
        users = User.objects.filter(
            is_active=True
        ).annotate(
            post_count=Count(
                'community_posts',
                filter=Q(community_posts__is_deleted=False)
            ),
            reply_count=Count(
                'community_replies',
                filter=Q(community_replies__is_deleted=False)
            ),
            likes_received=Count(
                'community_posts__post_likes',
                filter=Q(community_posts__is_deleted=False)
            ),
        ).annotate(
            total_score=F('post_count') * 3 + F('reply_count') + F('likes_received') * 2
        ).filter(
            total_score__gt=0
        ).order_by('-total_score')[:10]

        results = []
        for user in users:
            full_name = f"{user.first_name} {user.last_name}".strip()
            results.append({
                'id': user.id,
                'display_name': full_name or user.email.split('@')[0],
                'avatar': user.avatar.url if user.avatar else None,
                'is_pro': user.is_pro,
                'post_count': user.post_count,
                'reply_count': user.reply_count,
                'likes_received': user.likes_received,
                'total_score': user.total_score,
            })

        return Response(results)


# ─── Admin actions ───────────────────────────────────────

class PostPinToggleView(APIView):
    """Toggle pin on a post (admin only)."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]

    def post(self, request, slug):
        post = get_object_or_404(Post, slug=slug, is_deleted=False)
        post.is_pinned = not post.is_pinned
        post.save(update_fields=['is_pinned'])
        return Response({'is_pinned': post.is_pinned})


class PostLockToggleView(APIView):
    """Toggle lock on a post (admin only)."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]

    def post(self, request, slug):
        post = get_object_or_404(Post, slug=slug, is_deleted=False)
        post.is_locked = not post.is_locked
        post.save(update_fields=['is_locked'])
        return Response({'is_locked': post.is_locked})
