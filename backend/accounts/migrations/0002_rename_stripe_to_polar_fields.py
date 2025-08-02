# Generated manually
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='user',
            old_name='stripe_customer_id',
            new_name='polar_customer_id',
        ),
        migrations.RenameField(
            model_name='user',
            old_name='stripe_subscription_id',
            new_name='polar_subscription_id',
        ),
        migrations.RenameIndex(
            model_name='user',
            new_name='users_polar_c_0fdd23_idx',
            old_name='users_stripe__0fdd23_idx',
        ),
    ]