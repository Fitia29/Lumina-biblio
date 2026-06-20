"""
Management command: send_overdue_reminders

Sends one reminder e-mail per member who has at least one overdue,
un-returned book. Each member gets at most one email per 7 days
(tracked via Borrowing.last_reminder_sent), and stops automatically
once all their books are returned (there is simply nothing overdue
left to remind about).

Run manually:
    python manage.py send_overdue_reminders

Run automatically every week, schedule it with cron, e.g.:
    0 8 * * 1 cd /path/to/lumina && python manage.py send_overdue_reminders
"""
from collections import defaultdict

from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone

from library.models import Borrowing

REMINDER_INTERVAL_DAYS = 7


class Command(BaseCommand):
    help = 'Send weekly reminder emails to members with overdue, un-returned books.'

    def handle(self, *args, **options):
        today = timezone.localdate()
        overdue = (
            Borrowing.objects.filter(is_returned=False, due_date__lt=today)
            .select_related('member', 'book')
        )

        # Group overdue borrowings by member so each member gets ONE email
        # listing all of their late books, not one email per book.
        by_member = defaultdict(list)
        for borrowing in overdue:
            # Only remind if never reminded, or last reminder was >= 7 days ago.
            if borrowing.last_reminder_sent and (today - borrowing.last_reminder_sent).days < REMINDER_INTERVAL_DAYS:
                continue
            by_member[borrowing.member].append(borrowing)

        sent_count = 0
        for member, borrowings in by_member.items():
            if not member.email:
                continue

            lines = [
                f'Bonjour {member.full_name()},',
                '',
                'Vous avez le(s) livre(s) suivant(s) en retard :',
            ]
            for b in borrowings:
                lines.append(f'  - "{b.book.title}" (date de retour prévue : {b.due_date})')
            lines += [
                '',
                'Merci de bien vouloir le(s) rapporter dès que possible à la bibliothèque.',
                '',
                '— Lumina Library',
            ]
            message = '\n'.join(lines)

            send_mail(
                subject='Rappel : livre(s) en retard - Lumina Library',
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[member.email],
                fail_silently=True,
            )

            # Mark every overdue borrowing of this member as "reminded today"
            # so we don't email them again before next week.
            for b in borrowings:
                b.last_reminder_sent = today
                b.save(update_fields=['last_reminder_sent'])

            sent_count += 1

        self.stdout.write(self.style.SUCCESS(f'Reminder emails sent to {sent_count} member(s).'))
