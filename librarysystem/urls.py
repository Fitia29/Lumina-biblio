"""
Main URL configuration for the librarysystem project.

This file just points to the admin site, the language switcher,
and includes all the "library" app urls (login, dashboard, books,
categories, borrowings).
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # This gives us the "/i18n/setlang/" URL that our language switcher
    # form (in base.html) posts to in order to change the active language.
    path('i18n/', include('django.conf.urls.i18n')),

    path('', include('library.urls')),
]

# Serve uploaded images (book covers, category images) while DEBUG=True.
# In production, your hosting platform or a real web server normally
# handles this instead - see the README for notes on that.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
