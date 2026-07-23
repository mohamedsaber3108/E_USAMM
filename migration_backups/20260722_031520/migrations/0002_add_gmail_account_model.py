# Generated migration for GmailAccount model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='GmailAccount',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Friendly name for this email account', max_length=100)),
                ('email', models.EmailField(help_text='Gmail address for sending emails', max_length=254, unique=True)),
                ('credentials_file', models.CharField(default='gmail_credentials.json', help_text='Path to OAuth2 credentials JSON file', max_length=255)),
                ('is_active', models.BooleanField(default=True, help_text='Whether this account is active for sending')),
                ('is_primary', models.BooleanField(default=False, help_text='Primary account used by default')),
                ('daily_send_limit', models.PositiveIntegerField(default=500, help_text='Maximum emails per day (Gmail limit)')),
                ('sent_today', models.PositiveIntegerField(default=0, help_text='Number of emails sent today')),
                ('last_sent_date', models.DateField(blank=True, help_text='Date of last email sent (for reset)', null=True)),
                ('last_used', models.DateTimeField(blank=True, help_text='When this account was last used', null=True)),
                ('notes', models.TextField(blank=True, help_text='Admin notes for this account')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Gmail Account',
                'verbose_name_plural': 'Gmail Accounts',
                'ordering': ['-is_primary', '-is_active', 'name'],
            },
        ),
    ]