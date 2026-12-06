"""
Role-based access control.

*Roles* say what a staff member may **do**; they are Django ``Group`` rows
whose permission sets are defined here in code and synced to the database on
every ``migrate`` (see ``accounts.apps``), so all environments agree.

*Plans* say what a customer has **paid for**; they live in
``accounts.entitlements`` and are deliberately separate.

Roles
-----
- ``moderator`` — community moderation.
- ``support``   — service requests, and (audited) read access to user content.
- ``admin``     — everything an app operator needs, incl. granting the two
  roles above. Only a superuser may grant or remove ``admin`` itself.

Superusers implicitly hold every permission (Django semantics) and are the
"superadmin" tier; they are created with ``createsuperuser`` only.
"""

from __future__ import annotations

from typing import Dict, List

APP_LABEL = 'accounts'

# Codenames are defined on accounts.User.Meta.permissions.
ROLE_PERMISSIONS: Dict[str, List[str]] = {
    'moderator': [
        'moderate_community',
    ],
    'support': [
        'manage_service_requests',
        'view_user_content',
    ],
    'admin': [
        'moderate_community',
        'manage_service_requests',
        'view_user_content',
        'manage_users',
        'manage_user_roles',
        'view_audit_log',
        'bypass_plan_limits',
        'view_api_docs',
        'manage_billing_config',
        'view_usage_analytics',
    ],
}

ROLE_DESCRIPTIONS: Dict[str, str] = {
    'moderator': 'Approves, rejects, pins, locks and removes community content.',
    'support': 'Handles service requests; can view user content (every view is audited).',
    'admin': 'Full operator access: users, roles, audit log, billing config. Superuser-granted.',
}

# Roles that only a superuser may grant or revoke (prevents an admin from
# minting more admins / escalating peers).
SUPERUSER_ONLY_ROLES = {'admin'}

ALL_APP_PERMISSIONS = sorted({p for perms in ROLE_PERMISSIONS.values() for p in perms})


def perm(codename: str) -> str:
    """Fully-qualified permission string for ``user.has_perm``."""
    return f'{APP_LABEL}.{codename}'


def sync_roles(Group, Permission, verbosity: int = 0) -> None:
    """Create/update role groups so their permissions match ROLE_PERMISSIONS.

    Works with real or historical (migration) models. Idempotent.
    """
    perms = {
        p.codename: p
        for p in Permission.objects.filter(
            content_type__app_label=APP_LABEL, codename__in=ALL_APP_PERMISSIONS,
        )
    }
    missing = set(ALL_APP_PERMISSIONS) - set(perms)
    if missing:
        # Permissions are created by the post_migrate signal; on the very
        # first migrate they may not exist yet. The next sync fixes it.
        if verbosity:
            print(f'sync_roles: permissions not created yet: {sorted(missing)}')
        return
    for role, codenames in ROLE_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=role)
        group.permissions.set([perms[c] for c in codenames])


def user_app_permissions(user) -> List[str]:
    """The ROLE_PERMISSIONS codenames this user effectively holds."""
    if not getattr(user, 'is_authenticated', False) or not user.is_active:
        return []
    return [c for c in ALL_APP_PERMISSIONS if user.has_perm(perm(c))]


def is_privileged(user) -> bool:
    """True for anyone with staff powers (any role, staff flag or superuser)."""
    if not getattr(user, 'is_authenticated', False):
        return False
    return bool(user.is_superuser or user.is_staff or user_app_permissions(user))


class RoleChangeError(Exception):
    pass


def check_role_change(actor, target, role: str) -> None:
    """Raise RoleChangeError if ``actor`` may not grant/revoke ``role`` on ``target``."""
    if role not in ROLE_PERMISSIONS:
        raise RoleChangeError(f'Unknown role: {role}')
    if not actor.has_perm(perm('manage_user_roles')):
        raise RoleChangeError('You do not have permission to manage roles.')
    if actor.pk == target.pk:
        raise RoleChangeError('You cannot change your own roles.')
    if target.is_superuser and not actor.is_superuser:
        raise RoleChangeError("Only a superuser can change a superuser's roles.")
    if role in SUPERUSER_ONLY_ROLES and not actor.is_superuser:
        raise RoleChangeError(f'Only a superuser can grant or remove the "{role}" role.')
