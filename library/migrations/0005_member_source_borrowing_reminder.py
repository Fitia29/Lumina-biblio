from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0004_member_suspension_actionlog_update_borrowing'),
    ]

    operations = [
        migrations.AddField(
            model_name='member',
            name='source',
            field=models.CharField(
                choices=[('manual', 'Manual'), ('google_form', 'Google Form')],
                default='manual',
                max_length=20,
                verbose_name='source',
            ),
        ),
        migrations.AddField(
            model_name='borrowing',
            name='last_reminder_sent',
            field=models.DateField(blank=True, null=True, verbose_name='last reminder sent'),
        ),
    ]
