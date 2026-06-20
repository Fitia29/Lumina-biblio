from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0003_book_cover_category_image'),
    ]

    operations = [
        # 1. Create Member
        migrations.CreateModel(
            name='Member',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('last_name', models.CharField(max_length=100, verbose_name='last name')),
                ('first_name', models.CharField(max_length=100, verbose_name='first name')),
                ('birth_date', models.DateField(verbose_name='birth date')),
                ('email', models.EmailField(blank=True, verbose_name='email')),
                ('phone', models.CharField(blank=True, max_length=30, verbose_name='phone')),
                ('address', models.TextField(blank=True, verbose_name='address')),
                ('registered_at', models.DateTimeField(auto_now_add=True, verbose_name='registered at')),
            ],
            options={
                'verbose_name': 'member',
                'verbose_name_plural': 'members',
                'ordering': ['last_name', 'first_name'],
            },
        ),
        # 2. Create Suspension
        migrations.CreateModel(
            name='Suspension',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('start_date', models.DateField(verbose_name='start date')),
                ('end_date', models.DateField(verbose_name='end date')),
                ('reason', models.CharField(max_length=255, verbose_name='reason')),
                ('duration_days', models.PositiveIntegerField(verbose_name='duration (days)')),
                ('member', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='suspensions', to='library.member', verbose_name='member')),
            ],
            options={
                'verbose_name': 'suspension',
                'verbose_name_plural': 'suspensions',
                'ordering': ['-start_date'],
            },
        ),
        # 3. Create ActionLog
        migrations.CreateModel(
            name='ActionLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action_type', models.CharField(
                    choices=[
                        ('book_added', 'Book added'),
                        ('book_edited', 'Book edited'),
                        ('book_deleted', 'Book deleted'),
                        ('borrow_created', 'Borrowing recorded'),
                        ('return_done', 'Return recorded'),
                        ('member_added', 'Member added'),
                    ],
                    max_length=30, verbose_name='action type'
                )),
                ('description', models.CharField(max_length=255, verbose_name='description')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='date')),
            ],
            options={
                'verbose_name': 'action log',
                'verbose_name_plural': 'action logs',
                'ordering': ['-created_at'],
            },
        ),
        # 4. Add member FK to Borrowing (nullable first so existing rows don't break)
        migrations.AddField(
            model_name='borrowing',
            name='member',
            field=models.ForeignKey(
                null=True, blank=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='borrowings',
                to='library.member',
                verbose_name='member',
            ),
        ),
        # 5. Add due_date (nullable)
        migrations.AddField(
            model_name='borrowing',
            name='due_date',
            field=models.DateField(null=True, blank=True, verbose_name='due date'),
        ),
        # 6. Add actual_return_date
        migrations.AddField(
            model_name='borrowing',
            name='actual_return_date',
            field=models.DateField(null=True, blank=True, verbose_name='actual return date'),
        ),
        # 7. Add is_returned
        migrations.AddField(
            model_name='borrowing',
            name='is_returned',
            field=models.BooleanField(default=False, verbose_name='returned'),
        ),
        # 8. Remove old member_name field
        migrations.RemoveField(
            model_name='borrowing',
            name='member_name',
        ),
        # 9. Remove old return_date field (replaced by due_date + actual_return_date)
        migrations.RemoveField(
            model_name='borrowing',
            name='return_date',
        ),
    ]
