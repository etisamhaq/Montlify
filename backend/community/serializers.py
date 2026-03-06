from rest_framework import serializers
from django.utils import timezone
from .models import Category, Post, Reply, PostLike, ReplyLike, Bookmark


class AuthorSerializer(serializers.Serializer):
    """Lightweight author representation for community posts/replies."""
    id = serializers.UUIDField(read_only=True)
    email = serializers.EmailField(read_only=True)
    first_name = serializers.CharField(read_only=True)
    last_name = serializers.CharField(read_only=True)
    avatar = serializers.ImageField(read_only=True)
    is_pro = serializers.BooleanField(read_only=True)
    is_staff = serializers.BooleanField(read_only=True)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Build display name
        full_name = f"{instance.first_name} {instance.last_name}".strip()
        data['display_name'] = full_name or instance.email.split('@')[0]
        data['post_count'] = instance.community_posts.filter(is_deleted=False).count()
        return data


class CategorySerializer(serializers.ModelSerializer):
    post_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'icon', 'color',
                  'order', 'post_count']
        read_only_fields = ['id', 'slug', 'post_count']


class ReplySerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()

    class Meta:
        model = Reply
        fields = ['id', 'post', 'author', 'parent', 'content', 'is_solution',
                  'is_deleted', 'likes_count', 'is_liked', 'children',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'author', 'is_solution', 'is_deleted',
                           'likes_count', 'created_at', 'updated_at']

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return ReplyLike.objects.filter(user=request.user, reply=obj).exists()
        return False

    def get_children(self, obj):
        if obj.parent is not None:
            return []
        children = obj.children.filter(is_deleted=False).select_related('author')
        return ReplySerializer(children, many=True, context=self.context).data

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.is_deleted:
            data['content'] = '[This reply has been deleted]'
            data['author'] = None
        return data


class CreateReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = Reply
        fields = ['content', 'parent']

    def validate_parent(self, value):
        if value and value.parent is not None:
            raise serializers.ValidationError("Cannot nest replies more than one level deep.")
        return value


class PostListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for post listings."""
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ['id', 'author', 'category', 'title', 'slug', 'excerpt',
                  'tags', 'is_pinned', 'is_locked', 'views_count',
                  'likes_count', 'replies_count', 'is_liked', 'is_bookmarked',
                  'created_at', 'updated_at']
        read_only_fields = fields

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return PostLike.objects.filter(user=request.user, post=obj).exists()
        return False

    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return Bookmark.objects.filter(user=request.user, post=obj).exists()
        return False

    def get_excerpt(self, obj):
        if len(obj.content) > 200:
            return obj.content[:200] + '...'
        return obj.content


class PostDetailSerializer(serializers.ModelSerializer):
    """Full serializer for single post view."""
    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = ['id', 'author', 'category', 'title', 'slug', 'content',
                  'tags', 'is_pinned', 'is_locked', 'views_count',
                  'likes_count', 'replies_count', 'is_liked', 'is_bookmarked',
                  'replies', 'created_at', 'updated_at']
        read_only_fields = fields

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return PostLike.objects.filter(user=request.user, post=obj).exists()
        return False

    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return Bookmark.objects.filter(user=request.user, post=obj).exists()
        return False

    def get_replies(self, obj):
        # Only top-level replies (children are nested inside each)
        top_level = obj.replies.filter(
            parent__isnull=True, is_deleted=False
        ).select_related('author')
        return ReplySerializer(top_level, many=True, context=self.context).data


class CreatePostSerializer(serializers.ModelSerializer):
    category_id = serializers.UUIDField(write_only=True)

    class Meta:
        model = Post
        fields = ['title', 'content', 'tags', 'category_id']

    def validate_category_id(self, value):
        try:
            Category.objects.get(id=value, is_active=True)
        except Category.DoesNotExist:
            raise serializers.ValidationError("Invalid category.")
        return value

    def validate_title(self, value):
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Title must be at least 5 characters.")
        return value.strip()

    def validate_content(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Content must be at least 10 characters.")
        return value.strip()

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user

        # Free users: max 3 posts per day
        if not user.is_pro and not user.is_staff:
            today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_count = Post.objects.filter(
                author=user, created_at__gte=today_start, is_deleted=False
            ).count()
            if today_count >= 3:
                raise serializers.ValidationError(
                    "Free users can create up to 3 posts per day. Upgrade to Pro for unlimited posts."
                )
        return attrs

    def create(self, validated_data):
        category_id = validated_data.pop('category_id')
        category = Category.objects.get(id=category_id)
        validated_data['category'] = category
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)


class UpdatePostSerializer(serializers.ModelSerializer):
    category_id = serializers.UUIDField(write_only=True, required=False)

    class Meta:
        model = Post
        fields = ['title', 'content', 'tags', 'category_id']

    def validate_category_id(self, value):
        try:
            Category.objects.get(id=value, is_active=True)
        except Category.DoesNotExist:
            raise serializers.ValidationError("Invalid category.")
        return value

    def update(self, instance, validated_data):
        category_id = validated_data.pop('category_id', None)
        if category_id:
            instance.category = Category.objects.get(id=category_id)
        return super().update(instance, validated_data)


class LeaderboardSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    display_name = serializers.CharField()
    avatar = serializers.CharField(allow_null=True)
    is_pro = serializers.BooleanField()
    post_count = serializers.IntegerField()
    reply_count = serializers.IntegerField()
    likes_received = serializers.IntegerField()
    total_score = serializers.IntegerField()
