from rest_framework import status, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.db.models import Count, Sum, Q, F, Avg
from django.core.mail import send_mail
from django.conf import settings as django_settings
from datetime import datetime, timedelta
import logging

from tools.models import ToolUsage, Tool

logger = logging.getLogger(__name__)


class DashboardStatsView(APIView):
    """Get comprehensive dashboard statistics for the authenticated user"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        try:
            # Calculate time saved (estimate: 5 minutes per tool usage)
            total_usage = ToolUsage.objects.filter(user=user).count()
            time_saved_minutes = total_usage * 5
            time_saved_hours = round(time_saved_minutes / 60, 1)

            # Get unique tools used count
            tools_used_count = ToolUsage.objects.filter(user=user).values('tool').distinct().count()

            # Calculate changes from last month
            today = timezone.now()
            start_of_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            last_month_start = (start_of_month - timedelta(days=1)).replace(day=1)

            # Current month usage
            current_month_usage = ToolUsage.objects.filter(
                user=user,
                created_at__gte=start_of_month
            ).count()

            # Last month usage
            last_month_usage = ToolUsage.objects.filter(
                user=user,
                created_at__gte=last_month_start,
                created_at__lt=start_of_month
            ).count()

            # Calculate percentage change
            if last_month_usage > 0:
                usage_change = ((current_month_usage - last_month_usage) / last_month_usage) * 100
            else:
                usage_change = 100 if current_month_usage > 0 else 0

            # Get recent tool usage (last 5)
            recent_usage = ToolUsage.objects.filter(user=user).select_related('tool').order_by('-created_at')[:5]
            recent_tools = []

            for usage in recent_usage:
                recent_tools.append({
                    'id': usage.tool.slug,
                    'name': usage.tool.name,
                    'icon': usage.tool.icon,
                    'lastUsed': usage.created_at,
                    'processing_time': usage.processing_time,
                })

            # Get most used tools
            popular_tools = ToolUsage.objects.filter(user=user).values(
                'tool__id', 'tool__name', 'tool__category', 'tool__slug'
            ).annotate(
                usage_count=Count('id')
            ).order_by('-usage_count')[:6]

            # Format popular tools
            formatted_popular_tools = []
            for tool in popular_tools:
                formatted_popular_tools.append({
                    'id': tool['tool__slug'],
                    'name': tool['tool__name'],
                    'category': tool['tool__category'],
                    'usageCount': tool['usage_count'],
                })

            # Get usage trend for last 7 days
            usage_trend = []
            for i in range(7):
                date = today - timedelta(days=i)
                count = ToolUsage.objects.filter(
                    user=user,
                    created_at__date=date.date()
                ).count()
                usage_trend.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'count': count
                })
            usage_trend.reverse()

            # Get tool usage by category
            tool_categories = ToolUsage.objects.filter(user=user).values(
                'tool__category'
            ).annotate(
                count=Count('id')
            ).order_by('-count')

            # Get user's usage limit and current usage
            usage_limit = user.get_usage_limit()
            current_usage = user.monthly_usage_count
            usage_percentage = (current_usage / usage_limit) * 100 if usage_limit > 0 else 0

            response_data = {
                'stats': {
                    'monthly_usage': {
                        'current': current_usage,
                        'limit': usage_limit,
                        'percentage': usage_percentage,
                        'change': f"+{int(usage_change)}%" if usage_change > 0 else f"{int(usage_change)}%",
                        'changeType': 'positive' if usage_change > 0 else 'negative' if usage_change < 0 else 'neutral',
                    },
                    'tools_used': {
                        'value': tools_used_count,
                        'change': f'+{tools_used_count}' if tools_used_count > 0 else '0',
                        'changeType': 'positive' if tools_used_count > 0 else 'neutral',
                    },
                    'time_saved': {
                        'value': f'{time_saved_hours} hrs',
                        'change': f'+{round(time_saved_hours * 0.2, 1)} hrs',  # Estimate 20% increase
                        'changeType': 'positive' if time_saved_hours > 0 else 'neutral',
                    },
                },
                'recentTools': recent_tools,
                'popularTools': formatted_popular_tools,
                'usageTrend': usage_trend,
                'toolCategories': list(tool_categories),
            }

            return Response(response_data)

        except Exception as e:
            logger.error(f"Dashboard stats error: {e}")
            return Response(
                {'error': 'Failed to fetch dashboard statistics'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserActivityView(APIView):
    """Get detailed user activity and tool usage history"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        limit = int(request.query_params.get('limit', 10))
        offset = int(request.query_params.get('offset', 0))

        # Get tool usage with details
        activities = ToolUsage.objects.filter(
            user=user
        ).select_related('tool').order_by('-created_at')[offset:offset + limit]

        activity_data = []
        for activity in activities:
            activity_data.append({
                'id': str(activity.id),
                'tool': {
                    'id': activity.tool.slug,
                    'name': activity.tool.name,
                    'category': activity.tool.category,
                    'icon': activity.tool.icon,
                },
                'created_at': activity.created_at,
                'processing_time': activity.processing_time,
                'tokens_used': activity.tokens_used,
                'success': activity.error_message == '',
                'input_preview': activity.input_data.get('text', '')[:100] if activity.input_data else '',
                'output_preview': activity.output_data.get('result', '')[:100] if activity.output_data else '',
            })

        total_count = ToolUsage.objects.filter(user=user).count()

        return Response({
            'results': activity_data,
            'count': total_count,
            'next': offset + limit < total_count,
            'previous': offset > 0,
        })


class ToolUsageAnalyticsView(APIView):
    """Get detailed analytics for tool usage"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        period = request.query_params.get('period', '7d')  # 7d, 30d, 90d

        # Calculate date range
        end_date = timezone.now()
        if period == '7d':
            start_date = end_date - timedelta(days=7)
        elif period == '30d':
            start_date = end_date - timedelta(days=30)
        elif period == '90d':
            start_date = end_date - timedelta(days=90)
        else:
            start_date = end_date - timedelta(days=7)

        # Get usage by date
        usage_by_date = []
        current_date = start_date.date()
        while current_date <= end_date.date():
            count = ToolUsage.objects.filter(
                user=user,
                created_at__date=current_date
            ).count()
            usage_by_date.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'count': count,
            })
            current_date += timedelta(days=1)

        # Get usage by tool
        usage_by_tool = ToolUsage.objects.filter(
            user=user,
            created_at__gte=start_date
        ).values(
            'tool__name', 'tool__category'
        ).annotate(
            count=Count('id'),
            avg_processing_time=Avg('processing_time')
        ).order_by('-count')[:10]

        # Get usage by time of day
        usage_by_hour = []
        for hour in range(24):
            count = ToolUsage.objects.filter(
                user=user,
                created_at__gte=start_date,
                created_at__hour=hour
            ).count()
            usage_by_hour.append({
                'hour': hour,
                'count': count,
            })

        # Calculate success rate
        total_usage = ToolUsage.objects.filter(
            user=user,
            created_at__gte=start_date
        ).count()

        successful_usage = ToolUsage.objects.filter(
            user=user,
            created_at__gte=start_date,
            error_message=''
        ).count()

        success_rate = (successful_usage / total_usage * 100) if total_usage > 0 else 100

        return Response({
            'period': period,
            'usage_by_date': usage_by_date,
            'usage_by_tool': list(usage_by_tool),
            'usage_by_hour': usage_by_hour,
            'metrics': {
                'total_usage': total_usage,
                'success_rate': round(success_rate, 1),
                'avg_daily_usage': round(total_usage / len(usage_by_date), 1) if usage_by_date else 0,
            }
        })


class ContactFormSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    subject = serializers.CharField(max_length=255)
    message = serializers.CharField(min_length=10)


class ContactFormView(APIView):
    """Handle contact form submissions — sends email to site admin."""
    permission_classes = [AllowAny]
    serializer_class = ContactFormSerializer

    def post(self, request):
        serializer = ContactFormSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        admin_email = getattr(django_settings, 'CONTACT_FORM_EMAIL', None) or getattr(django_settings, 'DEFAULT_FROM_EMAIL', 'montlify.tech@gmail.com')
        subject = f"[Montlify Contact] {data['subject']}"
        body = (
            f"New contact form submission:\n\n"
            f"Name: {data['name']}\n"
            f"Email: {data['email']}\n"
            f"Subject: {data['subject']}\n\n"
            f"Message:\n{data['message']}"
        )

        try:
            send_mail(
                subject,
                body,
                django_settings.DEFAULT_FROM_EMAIL,
                [admin_email],
                fail_silently=False,
            )
        except Exception as e:
            logger.error(f"Contact form email failed: {e}")
            # Still return success — we don't want to expose email config issues
            # Log it and maybe store in DB in the future

        return Response({
            'message': 'Message sent successfully! We\'ll get back to you soon.'
        })