"""Keep existing staff working: put every non-superuser ``is_staff`` user into
the ``admin`` role. Previously ``is_staff`` granted all app-level powers; from
now on those come from roles, and ``is_staff`` only means "may open the Django
admin site". The group's permissions are filled in by ``sync_roles`` on
post_migrate.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    User = apps.get_model('accounts', 'User')
    admin_group, _ = Group.objects.get_or_create(name='admin')
    for user in User.objects.filter(is_staff=True, is_superuser=False):
        user.groups.add(admin_group)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_rbac_audit_mfa_token_version'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
