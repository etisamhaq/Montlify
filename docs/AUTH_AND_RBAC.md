# Authentication, roles & permissions

## Roles vs plans

| Concept | Answers | Lives in |
|---|---|---|
| **Role** | What a staff member may *do* | `backend/accounts/rbac.py` (Django Groups + permissions) |
| **Plan** | What a customer has *paid for* | `backend/accounts/entitlements.py` |

`is_staff` now only means "may open the Django admin site". It grants no app powers.

### Roles

| Role | Permissions |
|---|---|
| `moderator` | `moderate_community` |
| `support` | `manage_service_requests`, `view_user_content` (read-only, every view audited) |
| `admin` | all of the above + `manage_users`, `manage_user_roles`, `view_audit_log`, `bypass_plan_limits`, `view_api_docs`, `manage_billing_config`, `view_usage_analytics` |
| superuser | everything (create with `manage.py createsuperuser`) |

Role definitions are code. `migrate` syncs them to the database (post_migrate),
so every environment has identical groups. To change a role, edit
`ROLE_PERMISSIONS` and deploy.

Rules enforced by the API:
- Only a superuser can grant/remove `admin`, change a superuser, or deactivate an admin.
- Nobody can change their own roles or status.
- Every role change, deactivation, session revocation, moderation action and
  cross-user content view is written to the append-only audit log.

### Using it in code

```python
from accounts.permissions import HasPerm, RequiresFeature
from accounts.entitlements import has_feature, feature_limit

permission_classes = [IsAuthenticated, HasPerm('moderate_community')]
permission_classes = [IsAuthenticated, RequiresFeature('premium_tools')]

if has_feature(request.user, 'premium_tools'): ...
limit = feature_limit(request.user, 'agents_daily_runs')   # None = unlimited
```

Frontend (UI hints only — the API re-checks): `usePermissions().can('manage_users')`,
`<RequirePermission anyOf={['view_audit_log']}>`. `/api/auth/profile/` returns
`roles`, `permissions`, `plan`, `features`, `mfa_enabled`.

## Sessions

- Access token: 15 minutes, kept **in memory** by the SPA.
- Refresh token: **httpOnly cookie** `mt_refresh` (path `/api/auth/`, `SameSite=Lax`,
  `Secure` in production), rotated on every refresh, old ones blacklisted.
- In production the SPA calls `/api/*` on its own domain; `vercel.json` proxies it
  to Render, so the cookie is first-party in every browser (incl. Safari).
- Every token carries `tv` (the user's `token_version`). Password change/reset,
  deactivation, enabling/disabling 2FA and "sign out everywhere" bump it, which
  kills all existing tokens immediately.
- Pre-cookie sessions (refresh token in localStorage) migrate automatically while
  `AUTH_ALLOW_BODY_REFRESH=true`. Turn it off after a few weeks.

## Two-factor authentication

TOTP (any authenticator app) with 10 single-use recovery codes. Settings → Security.

- Login becomes two-step: password → `mfa_token` (5 min) → code (`/api/auth/mfa/verify/`).
- Codes can't be replayed; 5 wrong codes lock the second factor for 15 minutes.
- With `RBAC_REQUIRE_MFA=true` (default), anyone with a role must have signed in
  with 2FA before any privileged API call works (`403 code=mfa_required`), and the
  Django admin login asks for the code too.
- Locked out? A superuser deletes the user's MFA device in the Django admin.
- Set `MFA_ENCRYPTION_KEY` once and keep it; changing it invalidates every
  enrolled authenticator.

## Endpoints

| Method & path | Who |
|---|---|
| `POST /api/auth/token/refresh/` (cookie + `X-Requested-With`) | anyone with a session |
| `POST /api/auth/logout/`, `/logout-all/` | signed-in user |
| `GET /api/auth/mfa/`, `POST mfa/setup/ · confirm/ · disable/ · recovery-codes/` | signed-in user |
| `POST /api/auth/mfa/verify/` | second login step |
| `GET /api/auth/admin/roles/` | `manage_user_roles` |
| `GET /api/auth/admin/users/` | `manage_users` |
| `POST /api/auth/admin/users/<id>/roles/` | `manage_user_roles` |
| `POST /api/auth/admin/users/<id>/status/`, `/revoke-sessions/` | `manage_users` |
| `GET /api/auth/admin/audit-log/` | `view_audit_log` |
| `GET /api/auth/admin/usage/` | `view_usage_analytics` |

## Django admin hardening

- `ADMIN_URL` — move the admin off `/admin/`.
- `ADMIN_ALLOWED_IPS` — optional comma-separated IPs/CIDRs; others get 404.
- Login requires the 2FA code; only superusers can edit users there; audit
  events are read-only.
