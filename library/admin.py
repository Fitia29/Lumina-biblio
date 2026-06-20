from django.contrib import admin
from .models import Category, Book, Borrowing

# Registering these models lets us manage them from the
# Django admin site at /admin/ as well (handy for quick edits).
admin.site.register(Category)
admin.site.register(Book)
admin.site.register(Borrowing)
