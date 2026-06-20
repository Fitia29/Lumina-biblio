"""
Management command: import_members_from_sheet

Imports new members from the Google Sheet that collects responses to the
"Inscription" Google Form (see GOOGLE_SHEET_CSV_URL in settings.py).

Run manually:
    python manage.py import_members_from_sheet

Run automatically every few minutes, schedule it with cron, e.g.:
    */10 * * * * cd /path/to/lumina && python manage.py import_members_from_sheet
"""
from django.core.management.base import BaseCommand
from library.views import _import_members_from_sheet


class Command(BaseCommand):
    help = 'Import new members from the Google Sheet linked to the registration Google Form.'

    def handle(self, *args, **options):
        created, skipped = _import_members_from_sheet()
        self.stdout.write(self.style.SUCCESS(
            f'Import finished: {created} member(s) created, {skipped} row(s) skipped.'
        ))
