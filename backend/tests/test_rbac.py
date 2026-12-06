"""Role-based access control: roles, access matrix, role management, entitlements."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from accounts.entitlements import feature_limit, has_feature, plan_for
from accounts.models import AuditEvent
from accounts.rbac import ROLE_PERMISSIONS, perm
from accounts.tokens import issue_tokens
from community.models import Category, Post
from solutions.models import ServiceRequest

User = get_user_model()
PASSWORD = 'StrongPass123!'


def make_user(email, *roles, **extra):
    u = User.objects.create_user(email=email, password=PASSWORD, **extra)
    for r in roles:
        u.groups.add(Group.objects.get(name=r))
    return User.objects.get(pk=u.pk)  # fresh instance: no stale perm cache


def client_for(user, *, mfa=True):
    """API client with a real JWT (so the 'mfa' claim is exercised)."""
    c = APIClient()
    if user is not None:
        c.credentials(HTTP_AUTHORIZATION=f'Bearer {issue_tokens(user, mfa=mfa).access_token}')
    return c


@pytest.fixture
def people(db):
    return {
        'anon': None,
        'user': make_user('u@example.com'),
        'staff_flag_only': make_user('flag@example.com', is_staff=True),
        'moderator': make_user('mod@example.com', 'moderator'),
        'support': make_user('sup@example.com', 'support'),
        'admin': make_user('adm@example.com', 'admin'),
        'superuser': User.objects.create_superuser(email='root@example.com', password=PASSWORD),
    }


@pytest.fixture
def pending_post(db, people):
    cat = Category.objects.create(name='General', slug='general', description='', order=0)
    return Post.objects.create(
        author=people['user'], category=cat, title='Pending post title here',
        content='Long enough content for validation.', moderation_state=Post.ModerationState.PENDING,
    )


@pytest.fixture
def service_request(db):
    return ServiceRequest.objects.create(
        amount=799, service_type='automation', package_tier='growth', name='Jane',
        email='jane@example.com', business_type='SaaS', requirements='x' * 60,
        tools_used='Zapier', budget='1000_2500', timeline='standard',
    )


# ─── roles are defined in code and synced on migrate ──────────────────────


@pytest.mark.django_db
def test_role_groups_match_code():
    for role, codenames in ROLE_PERMISSIONS.items():
        group = Group.objects.get(name=role)
        assert sorted(group.permissions.values_list('codename', flat=True)) == sorted(codenames)


# ─── access matrix ────────────────────────────────────────────────────────

# (method, url-builder, {who: expected status})
DENY = 403
MATRIX = [
    ('get', lambda f: '/api/solutions/admin/requests/',
     {'anon': 401, 'user': DENY, 'staff_flag_only': DENY, 'moderator': DENY,
      'support': 200, 'admin': 200, 'superuser': 200}),
    ('get', lambda f: '/api/community/moderation/posts/pending/',
     {'anon': 401, 'user': DENY, 'staff_flag_only': DENY, 'moderator': 200,
      'support': DENY, 'admin': 200, 'superuser': 200}),
    ('get', lambda f: '/api/auth/admin/users/',
     {'anon': 401, 'user': DENY, 'staff_flag_only': DENY, 'moderator': DENY,
      'support': DENY, 'admin': 200, 'superuser': 200}),
    ('get', lambda f: '/api/auth/admin/roles/',
     {'anon': 401, 'user': DENY, 'moderator': DENY, 'support': DENY,
      'admin': 200, 'superuser': 200}),
    ('get', lambda f: '/api/auth/admin/audit-log/',
     {'anon': 401, 'user': DENY, 'staff_flag_only': DENY, 'moderator': DENY,
      'support': DENY, 'admin': 200, 'superuser': 200}),
]


@pytest.mark.django_db
@pytest.mark.parametrize('method,url,expected', MATRIX)
def test_access_matrix(people, pending_post, method, url, expected):
    for who, status_code in expected.items():
        resp = getattr(client_for(people[who]), method)(url(None))
        assert resp.status_code == status_code, f'{who} {method.upper()} {url(None)} -> {resp.status_code}'


@pytest.mark.django_db
def test_moderation_action_requires_moderate_permission(people, pending_post):
    url = f'/api/community/moderation/posts/{pending_post.slug}/approve/'
    for who in ('user', 'staff_flag_only', 'support'):
        assert client_for(people[who]).post(url).status_code == 403, who
    resp = client_for(people['moderator']).post(url)
    assert resp.status_code == 200
    assert AuditEvent.objects.filter(action='community.post_approved', actor=people['moderator']).exists()


@pytest.mark.django_db
def test_moderator_removing_others_post_is_audited(people, pending_post):
    pending_post.moderation_state = Post.ModerationState.PUBLISHED
    pending_post.save()
    resp = client_for(people['moderator']).delete(f'/api/community/posts/{pending_post.slug}/delete/')
    assert resp.status_code in (200, 204)
    assert AuditEvent.objects.filter(action='community.post_removed', target_id=str(pending_post.pk)).exists()


# ─── MFA enforcement for privileged actions ───────────────────────────────


@pytest.mark.django_db
def test_privileged_action_needs_mfa_session_when_required(settings, people, service_request):
    settings.RBAC_REQUIRE_MFA = True
    url = '/api/solutions/admin/requests/'
    resp = client_for(people['support'], mfa=False).get(url)
    assert resp.status_code == 403
    assert resp.data['code'] == 'mfa_required'
    assert client_for(people['support'], mfa=True).get(url).status_code == 200
    # Regular users are unaffected (no privileged endpoints involved).
    assert client_for(people['user'], mfa=False).get('/api/auth/profile/').status_code == 200


# ─── role management rules ────────────────────────────────────────────────


def _role(client, target, role, action='add'):
    return client.post(f'/api/auth/admin/users/{target.pk}/roles/', {'role': role, 'action': action}, format='json')


@pytest.mark.django_db
def test_admin_can_grant_and_revoke_moderator(people):
    admin, target = people['admin'], people['user']
    resp = _role(client_for(admin), target, 'moderator')
    assert resp.status_code == 200 and resp.data['roles'] == ['moderator']
    assert User.objects.get(pk=target.pk).has_perm(perm('moderate_community'))
    assert AuditEvent.objects.filter(action='role.granted', target_id=str(target.pk)).exists()

    assert _role(client_for(admin), target, 'moderator', 'remove').data['roles'] == []
    assert not User.objects.get(pk=target.pk).has_perm(perm('moderate_community'))
    assert AuditEvent.objects.filter(action='role.revoked').exists()


@pytest.mark.django_db
def test_admin_cannot_mint_admins_or_change_self(people):
    admin = people['admin']
    assert _role(client_for(admin), people['user'], 'admin').status_code == 403
    assert _role(client_for(admin), admin, 'moderator').status_code == 403
    assert _role(client_for(admin), people['superuser'], 'moderator').status_code == 403
    assert _role(client_for(admin), people['user'], 'wizard').status_code == 403


@pytest.mark.django_db
def test_superuser_can_grant_admin(people):
    resp = _role(client_for(people['superuser']), people['user'], 'admin')
    assert resp.status_code == 200 and 'admin' in resp.data['roles']


@pytest.mark.django_db
def test_moderator_cannot_manage_roles(people):
    assert _role(client_for(people['moderator']), people['user'], 'moderator').status_code == 403


@pytest.mark.django_db
def test_deactivating_user_revokes_their_sessions(people):
    target = people['user']
    target_client = client_for(target)
    assert target_client.get('/api/auth/profile/').status_code == 200

    resp = client_for(people['admin']).post(
        f'/api/auth/admin/users/{target.pk}/status/', {'is_active': False}, format='json')
    assert resp.status_code == 200 and resp.data['is_active'] is False
    assert target_client.get('/api/auth/profile/').status_code == 401
    assert AuditEvent.objects.filter(action='user.deactivated').exists()


@pytest.mark.django_db
def test_admin_cannot_deactivate_another_admin(people):
    other_admin = make_user('adm2@example.com', 'admin')
    resp = client_for(people['admin']).post(
        f'/api/auth/admin/users/{other_admin.pk}/status/', {'is_active': False}, format='json')
    assert resp.status_code == 403


@pytest.mark.django_db
def test_me_exposes_roles_permissions_and_plan(people):
    data = client_for(people['moderator']).get('/api/auth/profile/').data
    assert data['roles'] == ['moderator']
    assert data['permissions'] == ['moderate_community']
    assert data['plan'] == 'free'
    data = client_for(people['superuser']).get('/api/auth/profile/').data
    assert 'superuser' in data['roles'] and 'manage_user_roles' in data['permissions']


# ─── entitlements (plans) are separate from roles ─────────────────────────


@pytest.mark.django_db
def test_entitlements(people, pro_user):
    assert plan_for(people['user']) == 'free'
    assert not has_feature(people['user'], 'premium_tools')
    assert feature_limit(people['user'], 'community_daily_posts') == 3

    assert plan_for(pro_user) == 'pro'
    assert has_feature(pro_user, 'premium_tools')
    assert feature_limit(pro_user, 'community_daily_posts') is None

    # Roles don't buy features, except via bypass_plan_limits (admin).
    assert plan_for(people['moderator']) == 'free'
    assert plan_for(people['staff_flag_only']) == 'free'
    assert plan_for(people['admin']) == 'pro'


# ─── ownership: support can read (audited), never write ───────────────────


@pytest.mark.django_db
def test_user_content_access_is_owner_only_or_audited_read(people):
    from agents.models import Conversation

    conv = Conversation.objects.create(user=people['user'], title='private')
    url = f'/api/agents/chat/conversations/{conv.pk}/'

    assert client_for(people['moderator']).get(url).status_code == 404
    resp = client_for(people['support']).get(url)
    assert resp.status_code == 200
    assert AuditEvent.objects.filter(action='user_content.viewed', target_id=str(conv.pk)).exists()
    assert client_for(people['support']).patch(url, {'title': 'x'}, format='json').status_code == 404
    assert client_for(people['user']).get(url).status_code == 200


# ─── audit log is append-only ─────────────────────────────────────────────


@pytest.mark.django_db
def test_audit_events_are_append_only(people):
    from accounts import audit

    audit.record('test.event', actor=people['admin'])
    event = AuditEvent.objects.get(action='test.event')
    event.action = 'tampered'
    with pytest.raises(PermissionError):
        event.save()
    with pytest.raises(PermissionError):
        event.delete()
