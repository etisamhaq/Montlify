from django import forms
from django.conf import settings
from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.core.exceptions import ValidationError

from .models import AuditEvent, MFADevice, User


# ─── Django admin login with a second factor ──────────────────────────────


class MFAAdminAuthenticationForm(AdminAuthenticationForm):
    """Admin login that also asks for the authenticator code.

    Staff who have 2FA must enter a code; when RBAC_REQUIRE_MFA is on, staff
    without 2FA are refused until they enable it in the app.
    """

    otp_code = forms.CharField(
        label='Authentication code', required=False,
        widget=forms.TextInput(attrs={'autocomplete': 'one-time-code', 'inputmode': 'numeric'}),
        help_text='6-digit code from your authenticator app, or a recovery code.',
    )

    def clean(self):
        cleaned = super().clean()
        user = self.get_user()
        if user is None:
            return cleaned
        from . import mfa

        if mfa.has_confirmed_mfa(user):
            try:
                mfa.verify_second_factor(user, self.cleaned_data.get('otp_code') or '')
            except mfa.MFAError as exc:
                raise ValidationError(str(exc), code='mfa_invalid')
        elif getattr(settings, 'RBAC_REQUIRE_MFA', False):
            raise ValidationError(
                'Enable two-factor authentication in the app (Settings → Security) '
                'before signing in to the admin site.',
                code='mfa_required',
            )
        return cleaned


admin.site.login_form = MFAAdminAuthenticationForm
admin.site.login_template = 'admin/mfa_login.html'


# ─── models ───────────────────────────────────────────────────────────────


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ('-date_joined',)
    list_display = ('email', 'first_name', 'last_name', 'is_active', 'is_staff',
                    'is_superuser', 'subscription_tier', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'subscription_tier', 'groups')
    search_fields = ('email', 'first_name', 'last_name')
    readonly_fields = ('date_joined', 'last_login', 'token_version')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Profile', {'fields': ('first_name', 'last_name', 'username')}),
        ('Subscription', {'fields': ('subscription_tier', 'subscription_end_date')}),
        ('Access', {'fields': ('is_active', 'is_verified', 'is_staff', 'is_superuser',
                               'groups', 'token_version')}),
        ('Dates', {'fields': ('date_joined', 'last_login')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('email', 'password1', 'password2')}),
    )
    filter_horizontal = ('groups',)

    def has_change_permission(self, request, obj=None):
        # Role/staff changes go through the audited API; only superusers may
        # edit users here.
        return request.user.is_superuser


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor_email', 'action', 'target_type', 'target_repr', 'ip_address')
    list_filter = ('action',)
    search_fields = ('actor_email', 'action', 'target_id', 'target_repr')
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MFADevice)
class MFADeviceAdmin(admin.ModelAdmin):
    """Superusers can remove a device to help a locked-out user re-enroll."""
    list_display = ('user', 'confirmed', 'confirmed_at', 'created_at')
    fields = ('user', 'confirmed', 'confirmed_at', 'created_at')
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
