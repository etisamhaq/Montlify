from django.urls import path
from . import admin_views, security_views, views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('logout-all/', views.LogoutAllView.as_view(), name='logout_all'),
    path('token/refresh/', views.CookieTokenRefreshView.as_view(), name='token_refresh'),

    # Two-factor authentication
    path('mfa/', security_views.MFAStatusView.as_view(), name='mfa_status'),
    path('mfa/setup/', security_views.MFASetupView.as_view(), name='mfa_setup'),
    path('mfa/confirm/', security_views.MFAConfirmView.as_view(), name='mfa_confirm'),
    path('mfa/disable/', security_views.MFADisableView.as_view(), name='mfa_disable'),
    path('mfa/recovery-codes/', security_views.MFARecoveryCodesView.as_view(), name='mfa_recovery_codes'),
    path('mfa/verify/', security_views.MFALoginVerifyView.as_view(), name='mfa_verify'),

    # Operator APIs (role/permission protected)
    path('admin/roles/', admin_views.RoleListView.as_view(), name='admin_roles'),
    path('admin/users/', admin_views.AdminUserListView.as_view(), name='admin_users'),
    path('admin/users/<uuid:pk>/roles/', admin_views.AdminUserRoleView.as_view(), name='admin_user_roles'),
    path('admin/users/<uuid:pk>/status/', admin_views.AdminUserStatusView.as_view(), name='admin_user_status'),
    path('admin/users/<uuid:pk>/revoke-sessions/', admin_views.AdminUserRevokeSessionsView.as_view(), name='admin_user_revoke_sessions'),
    path('admin/audit-log/', admin_views.AuditLogListView.as_view(), name='admin_audit_log'),
    path('admin/usage/', admin_views.UsageAnalyticsView.as_view(), name='admin_usage'),

    # User profile
    path('profile/', views.UserProfileView.as_view(), name='profile'),

    # Usage info
    path('usage-info/', views.UsageInfoView.as_view(), name='usage_info'),

    # Password management
    path('password/reset/', views.PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('password/reset/confirm/', views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password/change/', views.ChangePasswordView.as_view(), name='password_change'),

    # Email verification
    path('email/verify/', views.EmailVerificationView.as_view(), name='email_verify'),
    path('email/resend-verification/', views.ResendVerificationEmailView.as_view(), name='resend_verification'),

    # Social / OAuth
    path('google/', views.GoogleAuthView.as_view(), name='google_auth'),
]