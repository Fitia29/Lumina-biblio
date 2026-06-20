import os
import csv
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.utils.translation import gettext as _
from django.utils import timezone
from django.db.models import Count, Q

from .models import Category, Book, Borrowing, Member, Suspension, ActionLog
from .forms import CategoryForm, BookForm, BorrowingForm, MemberForm

BORROW_DAYS = 14
MAX_ACTIVE_BORROWINGS = 3
LATE_THRESHOLD_DAYS = 7


def _log(action_type, description):
    ActionLog.objects.create(action_type=action_type, description=description)


def _import_members_from_sheet():
    """
    Simple, free Google Forms -> Django import (feature 3 & 10).

    How it works (no paid API needed):
    1. The Google Form's responses are linked to a Google Sheet.
    2. That Sheet is published to the web as CSV
       (Fichier > Partager > Publier sur le web > onglet "Réponses" > CSV).
    3. We download that public CSV URL (settings.GOOGLE_SHEET_CSV_URL) and
       create a Member for every row whose email isn't already in the database.

    Expected CSV columns (in this order, matching the Google Form fields):
    Horodateur, Nom, Prénom, Email, Téléphone, Adresse

    Returns (created_count, skipped_count).
    """
    url = settings.GOOGLE_SHEET_CSV_URL
    if not url:
        return 0, 0

    with urllib.request.urlopen(url, timeout=15) as response:
        content = response.read().decode('utf-8')

    reader = csv.DictReader(content.splitlines())
    created = 0
    skipped = 0
    for row in reader:
        # Be tolerant about column name casing/wording from the Google Form.
        email = (row.get('Email') or row.get('email') or '').strip()
        last_name = (row.get('Nom') or row.get('Last name') or '').strip()
        first_name = (row.get('Prénom') or row.get('First name') or '').strip()
        phone = (row.get('Téléphone') or row.get('Phone') or '').strip()
        address = (row.get('Adresse') or row.get('Address') or '').strip()

        if not last_name or not first_name:
            skipped += 1
            continue
        if email and Member.objects.filter(email=email).exists():
            skipped += 1
            continue

        Member.objects.create(
            last_name=last_name,
            first_name=first_name,
            email=email,
            phone=phone,
            address=address,
            birth_date=timezone.localdate(),  # not collected by the form; admin can edit later
            source=Member.SOURCE_GOOGLE_FORM,
        )
        created += 1

    if created:
        _log(ActionLog.MEMBER_ADDED, _(f'{created} member(s) imported from Google Forms'))
    return created, skipped


def _check_suspension(member):
    """Return active suspension or None."""
    return member.active_suspension()


def _apply_late_penalty(member, borrowing):
    """Create a suspension if the return is significantly late."""
    if not borrowing.actual_return_date:
        return
    late_days = (borrowing.actual_return_date - borrowing.due_date).days
    if late_days <= LATE_THRESHOLD_DAYS:
        return
    today = borrowing.actual_return_date
    year = today.year
    count = member.suspensions.filter(start_date__year=year).count()
    if count == 0:
        duration = 7
    elif count == 1:
        duration = 15
    else:
        duration = 30
    reason = _(f'Late return of "{borrowing.book.title}" by {late_days} days')
    Suspension.objects.create(
        member=member,
        start_date=today,
        end_date=today + timedelta(days=duration),
        reason=reason,
        duration_days=duration,
    )


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
class CustomLoginView(LoginView):
    template_name = 'library/login.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['demo_username'] = os.environ.get('DEMO_USERNAME', 'admin')
        context['demo_password'] = os.environ.get('DEMO_PASSWORD', 'admin12345')
        return context


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@login_required
def dashboard(request):
    total_books = Book.objects.count()
    total_categories = Category.objects.count()
    total_borrowings = Borrowing.objects.count()
    total_members = Member.objects.count()

    recent_actions = ActionLog.objects.all()[:20]

    top_books = (
        Book.objects.annotate(times_borrowed=Count('borrowings'))
        .filter(times_borrowed__gt=0)
        .order_by('-times_borrowed')[:10]
    )

    context = {
        'total_books': total_books,
        'total_categories': total_categories,
        'total_borrowings': total_borrowings,
        'total_members': total_members,
        'recent_actions': recent_actions,
        'top_books': top_books,
    }
    return render(request, 'library/dashboard.html', context)


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
@login_required
def category_list(request):
    q = request.GET.get('q', '').strip()
    qs = Category.objects.annotate(book_count=Count('books'))
    if q:
        qs = qs.filter(name__icontains=q)
    return render(request, 'library/category_list.html', {'categories': qs, 'q': q})


@login_required
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            cat = form.save()
            _log(ActionLog.BOOK_ADDED, _(f'Category "{cat.name}" added'))
            messages.success(request, _('Category created successfully.'))
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'library/category_form.html', {'form': form, 'title': _('Add Category')})


@login_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, _('Category updated successfully.'))
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    return render(request, 'library/category_form.html', {'form': form, 'title': _('Edit Category')})


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, _('Category deleted successfully.'))
        return redirect('category_list')
    return render(request, 'library/category_confirm_delete.html', {'category': category})


@login_required
def category_books(request, pk):
    category = get_object_or_404(Category, pk=pk)
    q = request.GET.get('q', '').strip()
    books = category.books.all()
    if q:
        books = books.filter(Q(title__icontains=q) | Q(author__icontains=q))
    return render(request, 'library/category_books.html', {
        'category': category, 'books': books, 'q': q,
    })


# ---------------------------------------------------------------------------
# Books
# ---------------------------------------------------------------------------
@login_required
def book_list(request):
    q = request.GET.get('q', '').strip()
    cat_id = request.GET.get('cat', '').strip()
    books = Book.objects.select_related('category').all()
    if q:
        books = books.filter(Q(title__icontains=q))
    if cat_id:
        books = books.filter(category_id=cat_id)
    categories = Category.objects.all()

    # Group the (already filtered) books by category, e.g.
    # INFORMATIQUE -> Django, Python, Java / ROMAN -> Le Petit Prince...
    grouped = []
    for cat in categories.order_by('name'):
        cat_books = [b for b in books if b.category_id == cat.id]
        if cat_books:
            grouped.append({'category': cat, 'books': cat_books})

    return render(request, 'library/book_list.html', {
        'books': books, 'q': q, 'categories': categories, 'cat_id': cat_id,
        'grouped_books': grouped,
    })


@login_required
def book_create(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save()
            _log(ActionLog.BOOK_ADDED, _(f'Book "{book.title}" added'))
            messages.success(request, _('Book added successfully.'))
            return redirect('book_list')
    else:
        form = BookForm()
    return render(request, 'library/book_form.html', {'form': form, 'title': _('Add Book')})


@login_required
def book_edit(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            _log(ActionLog.BOOK_EDITED, _(f'Book "{book.title}" edited'))
            messages.success(request, _('Book updated successfully.'))
            return redirect('book_list')
    else:
        form = BookForm(instance=book)
    return render(request, 'library/book_form.html', {'form': form, 'title': _('Edit Book')})


@login_required
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        title = book.title
        book.delete()
        _log(ActionLog.BOOK_DELETED, _(f'Book "{title}" deleted'))
        messages.success(request, _('Book deleted successfully.'))
        return redirect('book_list')
    return render(request, 'library/book_confirm_delete.html', {'book': book})


# ---------------------------------------------------------------------------
# Members
# ---------------------------------------------------------------------------
@login_required
def member_list(request):
    q = request.GET.get('q', '').strip()
    members = Member.objects.all()
    if q:
        members = members.filter(
            Q(last_name__icontains=q) | Q(first_name__icontains=q) | Q(email__icontains=q)
        )
    # Stats about members imported automatically via the Google Form.
    form_members = Member.objects.filter(source=Member.SOURCE_GOOGLE_FORM)
    form_count = form_members.count()
    last_form_member = form_members.order_by('-registered_at').first()
    return render(request, 'library/member_list.html', {
        'members': members, 'q': q,
        'form_count': form_count,
        'last_form_registration': last_form_member.registered_at if last_form_member else None,
    })


@login_required
def member_invite(request):
    """
    Show the Google Form registration link (feature 10).
    The admin can copy it or open it, then send it to the future member
    via WhatsApp, Messenger, email or SMS. No manual data entry needed:
    once the form is submitted, run "Import now" (or the scheduled
    `import_members_from_sheet` command) to create the Member automatically.
    """
    if request.method == 'POST' and request.POST.get('action') == 'import_now':
        created, skipped = _import_members_from_sheet()
        if created:
            messages.success(request, _(f'{created} new member(s) imported from Google Forms.'))
        else:
            messages.info(request, _('No new submissions found.'))
        return redirect('member_invite')

    form_count = Member.objects.filter(source=Member.SOURCE_GOOGLE_FORM).count()
    last_form_member = (
        Member.objects.filter(source=Member.SOURCE_GOOGLE_FORM).order_by('-registered_at').first()
    )
    return render(request, 'library/member_invite.html', {
        'google_form_url': settings.GOOGLE_FORM_URL,
        'sheet_configured': bool(settings.GOOGLE_SHEET_CSV_URL),
        'form_count': form_count,
        'last_form_registration': last_form_member.registered_at if last_form_member else None,
    })


def member_register(request):
    """Public registration page – no login required."""
    if request.method == 'POST':
        form = MemberForm(request.POST)
        if form.is_valid():
            member = form.save()
            _log(ActionLog.MEMBER_ADDED, _(f'Member "{member.full_name()}" registered'))
            messages.success(request, _('Registration successful. Welcome!'))
            return redirect('member_register')
    else:
        form = MemberForm()
    return render(request, 'library/member_register.html', {'form': form})


@login_required
def member_detail(request, pk):
    member = get_object_or_404(Member, pk=pk)
    active_borrowings = member.borrowings.filter(is_returned=False).select_related('book')
    returned = member.borrowings.filter(is_returned=True).select_related('book')
    suspensions = member.suspensions.all()
    suspension = member.active_suspension()
    return render(request, 'library/member_detail.html', {
        'member': member,
        'active_borrowings': active_borrowings,
        'returned': returned,
        'suspensions': suspensions,
        'suspension': suspension,
    })


@login_required
def member_delete(request, pk):
    member = get_object_or_404(Member, pk=pk)
    if request.method == 'POST':
        member.delete()
        messages.success(request, _('Member deleted successfully.'))
        return redirect('member_list')
    return render(request, 'library/member_confirm_delete.html', {'member': member})


# ---------------------------------------------------------------------------
# Borrowings
# ---------------------------------------------------------------------------
@login_required
def borrowing_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()
    borrowings = Borrowing.objects.select_related('book', 'member').all()
    if q:
        borrowings = borrowings.filter(
            Q(book__title__icontains=q) |
            Q(member__last_name__icontains=q) |
            Q(member__first_name__icontains=q)
        )
    if status == 'active':
        borrowings = borrowings.filter(is_returned=False)
    elif status == 'returned':
        borrowings = borrowings.filter(is_returned=True)
    elif status == 'overdue':
        borrowings = borrowings.filter(is_returned=False, due_date__lt=timezone.localdate())
    # Date range filter (on the borrow date).
    if date_from:
        borrowings = borrowings.filter(borrow_date__gte=date_from)
    if date_to:
        borrowings = borrowings.filter(borrow_date__lte=date_to)
    return render(request, 'library/borrowing_list.html', {
        'borrowings': borrowings, 'q': q, 'status': status,
        'date_from': date_from, 'date_to': date_to,
    })


@login_required
def borrowing_history(request):
    """History of all borrowings, grouped by member (feature 5)."""
    q = request.GET.get('q', '').strip()
    members = Member.objects.prefetch_related('borrowings__book').all()
    if q:
        members = members.filter(Q(last_name__icontains=q) | Q(first_name__icontains=q))
    # Only keep members that actually have at least one borrowing.
    members_with_history = [m for m in members if m.borrowings.exists()]
    return render(request, 'library/borrowing_history.html', {
        'members': members_with_history, 'q': q,
    })


@login_required
def borrowing_create(request):
    if request.method == 'POST':
        form = BorrowingForm(request.POST)
        if form.is_valid():
            member = form.cleaned_data['member']
            books = form.cleaned_data['books']
            # The borrow date is never user-editable: it is always "today".
            borrow_date = timezone.localdate()
            due_date = borrow_date + timedelta(days=BORROW_DAYS)

            # Check suspension
            suspension = _check_suspension(member)
            if suspension:
                messages.error(request, _(
                    f'{member.full_name()} is suspended until {suspension.end_date}. '
                    f'Reason: {suspension.reason}'
                ))
                return render(request, 'library/borrowing_form.html', {
                    'form': form, 'title': _('New Borrowing'),
                })

            # Check borrow limit: a member can never hold more than
            # MAX_ACTIVE_BORROWINGS (3) un-returned books at the same time,
            # counting the books already borrowed PLUS the ones being added now.
            active_count = member.borrowings.filter(is_returned=False).count()
            if active_count + len(books) > MAX_ACTIVE_BORROWINGS:
                remaining = max(MAX_ACTIVE_BORROWINGS - active_count, 0)
                messages.error(request, _(
                    f'{member.full_name()} already has {active_count} active borrowing(s). '
                    f'Only {remaining} more book(s) can be borrowed (limit: {MAX_ACTIVE_BORROWINGS}).'
                ))
                return render(request, 'library/borrowing_form.html', {
                    'form': form, 'title': _('New Borrowing'),
                })

            # Check each book: not already borrowed by this member, and in stock.
            for book in books:
                if member.borrowings.filter(book=book, is_returned=False).exists():
                    messages.error(request, _(
                        f'{member.full_name()} has already borrowed "{book.title}" and has not returned it yet.'
                    ))
                    return render(request, 'library/borrowing_form.html', {
                        'form': form, 'title': _('New Borrowing'),
                    })
                if book.quantity < 1:
                    messages.error(request, _(f'"{book.title}" is out of stock.'))
                    return render(request, 'library/borrowing_form.html', {
                        'form': form, 'title': _('New Borrowing'),
                    })

            # All good – create one Borrowing row per book (multiple borrowing).
            titles = []
            for book in books:
                Borrowing.objects.create(
                    member=member, book=book,
                    borrow_date=borrow_date, due_date=due_date,
                )
                book.quantity -= 1
                book.save()
                titles.append(book.title)

            _log(ActionLog.BORROW_CREATED, _(
                f'{member.full_name()} borrowed {", ".join(titles)}'
            ))
            messages.success(request, _('Borrowing recorded successfully.'))
            return redirect('borrowing_list')
    else:
        form = BorrowingForm()
    return render(request, 'library/borrowing_form.html', {'form': form, 'title': _('New Borrowing')})


@login_required
def borrowing_return(request, pk):
    borrowing = get_object_or_404(Borrowing, pk=pk)
    if borrowing.is_returned:
        messages.error(request, _('This borrowing has already been returned.'))
        return redirect('borrowing_list')
    if request.method == 'POST':
        today = timezone.localdate()
        borrowing.actual_return_date = today
        borrowing.is_returned = True
        borrowing.save()
        borrowing.book.quantity += 1
        borrowing.book.save()
        _apply_late_penalty(borrowing.member, borrowing)
        _log(ActionLog.RETURN_DONE, _(
            f'{borrowing.member.full_name()} returned "{borrowing.book.title}"'
        ))
        messages.success(request, _('Return recorded successfully.'))
        return redirect('borrowing_list')
    return render(request, 'library/borrowing_return_confirm.html', {'borrowing': borrowing})


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
@login_required
def settings_view(request):
    user = request.user
    pw_form = PasswordChangeForm(user)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'profile':
            user.first_name = request.POST.get('first_name', '').strip()
            user.last_name = request.POST.get('last_name', '').strip()
            new_email = request.POST.get('email', '').strip()
            user.email = new_email
            user.save()
            messages.success(request, _('Profile updated successfully.'))
            return redirect('settings')
        elif action == 'password':
            pw_form = PasswordChangeForm(user, request.POST)
            if pw_form.is_valid():
                pw_form.save()
                update_session_auth_hash(request, pw_form.user)
                messages.success(request, _('Password changed successfully.'))
                return redirect('settings')
    return render(request, 'library/settings.html', {'pw_form': pw_form})
