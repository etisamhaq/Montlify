"""Operator APIs: user & role management and the audit log.

All endpoints require a specific permission (and MFA when
``RBAC_REQUIRE_MFA`` is on) — never just ``is_staff``.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Q
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import audit
from .entitlements import plan_for
from .models import AuditEvent, MFADevice
from .permissions import HasPerm
from .rbac import ROLE_DESCRIPTIONS, ROLE_PERMISSIONS, RoleChangeError, check_role_change

User = get_user_model()


# ─── serializers ──────────────────────────────────────────────────────────


class AdminUserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    mfa_enabled = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'is_active', 'is_staff', 'is_superuser',
                  'is_verified', 'roles', 'mfa_enabled', 'plan', 'date_joined', 'last_login')

    def get_roles(self, obj):
        return sorted(g.name for g in obj.groups.all())

    def get_mfa_enabled(self, obj):
        return obj.pk in self.context.get('mfa_user_ids', set())

    def get_plan(self, obj):
        return 'pro' if obj.is_pro else 'free'


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = ('id', 'created_at', 'actor', 'actor_email', 'action', 'target_type',
                  'target_id', 'target_repr', 'metadata', 'ip_address', 'user_agent')


def _user_context(users) -> dict:
    ids = [u.pk for u in users]
    return {'mfa_user_ids': set(
        MFADevice.objects.filter(user_id__in=ids, confirmed=True).values_list('user_id', flat=True)
    )}


# ─── roles ────────────────────────────────────────────────────────────────


class RoleListView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasPerm('manage_user_roles')]

    def get(self, request):
        counts = {g.name: g.user_set.count() for g in Group.objects.filter(name__in=ROLE_PERMISSIONS)}
        return Response([
            {'name': name, 'description': ROLE_DESCRIPTIONS.get(name, ''),
             'permissions': perms, 'member_count': counts.get(name, 0)}
            for name, perms in ROLE_PERMISSIONS.items()
        ])


# ─── users ────────────────────────────────────────────────────────────────


class AdminUserListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated, HasPerm('manage_users')]
    serializer_class = AdminUserSerializer

    def get_queryset(self):
        qs = User.objects.all().prefetch_related('groups').order_by('-date_joined')
        q = (self.request.query_params.get('search') or '').strip()
        if q:
            qs = qs.filter(Q(email__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
        role = self.request.query_params.get('role')
        if role == 'any':
            qs = qs.filter(Q(groups__isnull=False) | Q(is_superuser=True)).distinct()
        elif role:
            qs = qs.filter(groups__name=role)
        return qs

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        ctx = {**self.get_serializer_context(), **_user_context(page)}
        return self.get_paginated_response(AdminUserSerializer(page, many=True, context=ctx).data)


def _get_target(pk):
    return User.objects.filter(pk=pk).prefetch_related('groups').first()


def _user_payload(request, user):
    return AdminUserSerializer(user, context=_user_context([user])).data


class AdminUserRoleView(APIView):
    """POST ``{"role": "moderator", "action": "add"|"remove"}``."""
    permission_classes = [permissions.IsAuthenticated, HasPerm('manage_user_roles')]

    def post(self, request, pk):
        target = _get_target(pk)
        if target is None:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        role = str(request.data.get('role') or '')
        action = request.data.get('action')
        if action not in ('add', 'remove'):
            return Response({'detail': 'action must be "add" or "remove".'},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            check_role_change(request.user, target, role)
        except RoleChangeError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_403_FORBIDDEN)

        group, _ = Group.objects.get_or_create(name=role)
        if action == 'add':
            target.groups.add(group)
        else:
            target.groups.remove(group)
        audit.record(f'role.{"granted" if action == "add" else "revoked"}',
                     request=request, target=target, role=role)
        target = _get_target(pk)
        return Response(_user_payload(request, target))


class AdminUserStatusView(APIView):
    """POST ``{"is_active": false}`` to deactivate (signs the user out everywhere)."""
    permission_classes = [permissions.IsAuthenticated, HasPerm('manage_users')]

    def post(self, request, pk):
        target = _get_target(pk)
        if target is None:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        if 'is_active' not in request.data:
            return Response({'detail': 'is_active is required.'}, status=status.HTTP_400_BAD_REQUEST)
        active = request.data.get('is_active') in (True, 'true', 'True', 1, '1')
        if target.pk == request.user.pk:
            return Response({'detail': 'You cannot change your own account status.'},
                            status=status.HTTP_403_FORBIDDEN)
        if (target.is_superuser or target.groups.filter(name='admin').exists()) and not request.user.is_superuser:
            return Response({'detail': 'Only a superuser can change the status of an admin.'},
                            status=status.HTTP_403_FORBIDDEN)
        target.is_active = active
        target.save(update_fields=['is_active'])
        if not active:
            target.revoke_all_tokens()
        audit.record('user.reactivated' if active else 'user.deactivated', request=request, target=target)
        return Response(_user_payload(request, target))


class AdminUserRevokeSessionsView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasPerm('manage_users')]

    def post(self, request, pk):
        target = _get_target(pk)
        if target is None:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        if target.is_superuser and not request.user.is_superuser:
            return Response({'detail': "Only a superuser can sign out a superuser."},
                            status=status.HTTP_403_FORBIDDEN)
        target.revoke_all_tokens()
        audit.record('auth.sessions_revoked', request=request, target=target, scope='admin')
        return Response({'detail': 'User signed out of all devices.'})


# ─── audit log ────────────────────────────────────────────────────────────


class AuditLogListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated, HasPerm('view_audit_log')]
    serializer_class = AuditEventSerializer

    def get_queryset(self):
        qs = AuditEvent.objects.all()
        params = self.request.query_params
        if params.get('action'):
            qs = qs.filter(action__startswith=params['action'])
        if params.get('actor'):
            qs = qs.filter(actor_email__icontains=params['actor'])
        if params.get('target_id'):
            qs = qs.filter(target_id=params['target_id'])
        return qs


class UsageAnalyticsView(APIView):
    """GET /api/auth/admin/usage/?days=30 — who uses what, and what it costs."""
    permission_classes = [permissions.IsAuthenticated, HasPerm('view_usage_analytics')]

    def get(self, request):
        from .usage_analytics import MAX_DAYS, build_usage_report

        try:
            days = int(request.query_params.get('days', 30))
        except (TypeError, ValueError):
            return Response({'detail': 'days must be a number.'}, status=400)
        if not 1 <= days <= MAX_DAYS:
            return Response({'detail': f'days must be between 1 and {MAX_DAYS}.'}, status=400)
        return Response(build_usage_report(days))
