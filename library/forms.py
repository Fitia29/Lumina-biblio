from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Category, Book, Borrowing, Member

INPUT_CLASSES = (
    'w-full rounded-xl border border-amber-200 dark:border-gray-600 px-4 py-2.5 text-sm '
    'text-gray-800 dark:text-gray-100 dark:bg-gray-700 focus:border-amber-400 focus:ring-2 '
    'focus:ring-amber-200 dark:focus:ring-amber-800 focus:outline-none transition'
)

FILE_INPUT_CLASSES = (
    'w-full text-sm text-gray-600 dark:text-gray-300 '
    'border border-amber-200 dark:border-gray-600 rounded-xl cursor-pointer '
    'file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 '
    'file:bg-amber-50 file:text-amber-700 file:text-sm file:font-medium '
    'hover:file:bg-amber-100'
)

SELECT_CLASSES = (
    'w-full rounded-xl border border-amber-200 dark:border-gray-600 px-4 py-2.5 text-sm '
    'text-gray-800 dark:text-gray-100 dark:bg-gray-700 focus:border-amber-400 focus:ring-2 '
    'focus:ring-amber-200 focus:outline-none transition'
)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('e.g. Fiction')}),
            'image': forms.ClearableFileInput(attrs={'class': FILE_INPUT_CLASSES}),
        }


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['title', 'author', 'quantity', 'category', 'cover']
        widgets = {
            'title': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('Book title')}),
            'author': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('Author name')}),
            'quantity': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'min': 0}),
            'category': forms.Select(attrs={'class': SELECT_CLASSES}),
            'cover': forms.ClearableFileInput(attrs={'class': FILE_INPUT_CLASSES}),
        }


class BorrowingForm(forms.Form):
    """
    Form for creating a borrowing.

    - `member`: who is borrowing.
    - `books`: 1 to 3 books selected with checkboxes (multiple borrowing).
    The borrow date is NOT part of this form: it is always set to "today"
    automatically in the view (see views.borrowing_create), and is never
    editable by the user.
    """
    member = forms.ModelChoiceField(
        queryset=Member.objects.all(),
        widget=forms.Select(attrs={'class': SELECT_CLASSES}),
        label=_('Member'),
    )
    books = forms.ModelMultipleChoiceField(
        queryset=Book.objects.select_related('category').all(),
        widget=forms.CheckboxSelectMultiple,
        label=_('Books (1 to 3)'),
    )

    def clean_books(self):
        books = self.cleaned_data['books']
        if not books:
            raise forms.ValidationError(_('Please select at least one book.'))
        if len(books) > 3:
            raise forms.ValidationError(_('You can select a maximum of 3 books per borrowing.'))
        return books


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['last_name', 'first_name', 'birth_date', 'email', 'phone', 'address']
        widgets = {
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('Last name')}),
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('First name')}),
            'birth_date': forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('email@example.com')}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': _('+261 ...')}),
            'address': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 3, 'placeholder': _('Address')}),
        }
