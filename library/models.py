from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(_('name'), max_length=100, unique=True)
    image = models.ImageField(_('image'), upload_to='categories/', blank=True, null=True)

    class Meta:
        ordering = ['name']
        verbose_name = _('category')
        verbose_name_plural = _('categories')

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField(_('title'), max_length=200)
    author = models.CharField(_('author'), max_length=200)
    quantity = models.PositiveIntegerField(_('quantity'), default=1)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE,
        related_name='books', verbose_name=_('category'),
    )
    cover = models.ImageField(_('cover image'), upload_to='books/', blank=True, null=True)

    class Meta:
        ordering = ['title']
        verbose_name = _('book')
        verbose_name_plural = _('books')

    def __str__(self):
        return self.title


class Member(models.Model):
    last_name = models.CharField(_('last name'), max_length=100)
    first_name = models.CharField(_('first name'), max_length=100)
    birth_date = models.DateField(_('birth date'))
    email = models.EmailField(_('email'), blank=True)
    phone = models.CharField(_('phone'), max_length=30, blank=True)
    address = models.TextField(_('address'), blank=True)
    registered_at = models.DateTimeField(_('registered at'), auto_now_add=True)

    # Where this member came from. "google_form" lets us track members that
    # were created automatically from a Google Forms / Google Sheets import
    # (see library/management/commands/import_members_from_sheet.py).
    SOURCE_MANUAL = 'manual'
    SOURCE_GOOGLE_FORM = 'google_form'
    SOURCE_CHOICES = [
        (SOURCE_MANUAL, _('Manual')),
        (SOURCE_GOOGLE_FORM, _('Google Form')),
    ]
    source = models.CharField(_('source'), max_length=20, choices=SOURCE_CHOICES, default=SOURCE_MANUAL)

    class Meta:
        ordering = ['last_name', 'first_name']
        verbose_name = _('member')
        verbose_name_plural = _('members')

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    def active_borrowings(self):
        return self.borrowings.filter(is_returned=False)

    def active_suspension(self):
        today = timezone.localdate()
        return self.suspensions.filter(start_date__lte=today, end_date__gte=today).first()

    def late_count_this_year(self):
        year = timezone.localdate().year
        return self.suspensions.filter(start_date__year=year).count()


class Borrowing(models.Model):
    member = models.ForeignKey(
        Member, on_delete=models.CASCADE,
        related_name='borrowings', verbose_name=_('member'),
    )
    book = models.ForeignKey(
        Book, on_delete=models.CASCADE,
        related_name='borrowings', verbose_name=_('book'),
    )
    borrow_date = models.DateField(_('borrow date'))
    due_date = models.DateField(_('due date'))
    actual_return_date = models.DateField(_('actual return date'), blank=True, null=True)
    is_returned = models.BooleanField(_('returned'), default=False)
    # Last date a weekly overdue-reminder email was sent for this borrowing.
    # Used by the `send_overdue_reminders` management command so we email
    # the member at most once per week, and stop once the book is returned.
    last_reminder_sent = models.DateField(_('last reminder sent'), blank=True, null=True)

    class Meta:
        ordering = ['-borrow_date']
        verbose_name = _('borrowing')
        verbose_name_plural = _('borrowings')

    def __str__(self):
        return f'{self.member} - {self.book.title}'

    def is_overdue(self):
        if self.is_returned:
            return False
        return timezone.localdate() > self.due_date

    def days_overdue(self):
        if self.is_returned or not self.is_overdue():
            return 0
        return (timezone.localdate() - self.due_date).days

    def status_label(self):
        if self.is_returned:
            return 'returned'
        if self.is_overdue():
            return 'overdue'
        return 'active'


class Suspension(models.Model):
    member = models.ForeignKey(
        Member, on_delete=models.CASCADE,
        related_name='suspensions', verbose_name=_('member'),
    )
    start_date = models.DateField(_('start date'))
    end_date = models.DateField(_('end date'))
    reason = models.CharField(_('reason'), max_length=255)
    duration_days = models.PositiveIntegerField(_('duration (days)'))

    class Meta:
        ordering = ['-start_date']
        verbose_name = _('suspension')
        verbose_name_plural = _('suspensions')

    def __str__(self):
        return f'{self.member} suspended until {self.end_date}'


class ActionLog(models.Model):
    BOOK_ADDED = 'book_added'
    BOOK_EDITED = 'book_edited'
    BOOK_DELETED = 'book_deleted'
    BORROW_CREATED = 'borrow_created'
    RETURN_DONE = 'return_done'
    MEMBER_ADDED = 'member_added'

    ACTION_CHOICES = [
        (BOOK_ADDED, _('Book added')),
        (BOOK_EDITED, _('Book edited')),
        (BOOK_DELETED, _('Book deleted')),
        (BORROW_CREATED, _('Borrowing recorded')),
        (RETURN_DONE, _('Return recorded')),
        (MEMBER_ADDED, _('Member added')),
    ]

    action_type = models.CharField(_('action type'), max_length=30, choices=ACTION_CHOICES)
    description = models.CharField(_('description'), max_length=255)
    created_at = models.DateTimeField(_('date'), auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = _('action log')
        verbose_name_plural = _('action logs')

    def __str__(self):
        return f'{self.action_type} – {self.description}'
