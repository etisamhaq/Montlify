from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _sync_roles(sender, using='default', verbosity=1, **kwargs):
    from django.contrib.auth.models import Group, Permission

    from .rbac import sync_roles

    sync_roles(Group, Permission, verbosity=verbosity)


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        # Runs after django.contrib.auth has created this app's permissions
        # (auth is earlier in INSTALLED_APPS, so its receiver fires first).
        post_migrate.connect(_sync_roles, sender=self, dispatch_uid='accounts.sync_roles')
