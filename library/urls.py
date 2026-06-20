from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

urlpatterns = [
    # Auth
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Categories
    path('categories/', views.category_list, name='category_list'),
    path('categories/add/', views.category_create, name='category_create'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('categories/<int:pk>/books/', views.category_books, name='category_books'),

    # Books
    path('books/', views.book_list, name='book_list'),
    path('books/add/', views.book_create, name='book_create'),
    path('books/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('books/<int:pk>/delete/', views.book_delete, name='book_delete'),

    # Members
    path('members/', views.member_list, name='member_list'),
    path('members/invite/', views.member_invite, name='member_invite'),
    path('members/register/', views.member_register, name='member_register'),
    path('members/<int:pk>/', views.member_detail, name='member_detail'),
    path('members/<int:pk>/delete/', views.member_delete, name='member_delete'),

    # Borrowings
    path('borrowings/', views.borrowing_list, name='borrowing_list'),
    path('borrowings/history/', views.borrowing_history, name='borrowing_history'),
    path('borrowings/add/', views.borrowing_create, name='borrowing_create'),
    path('borrowings/<int:pk>/return/', views.borrowing_return, name='borrowing_return'),

    # Settings
    path('settings/', views.settings_view, name='settings'),
]
