from django.urls import path
from . import admin_views

urlpatterns = [
    path('', admin_views.admin_dashboard, name='admin_dashboard'),
    path('questions/', admin_views.questions_list, name='admin_questions'),
    path('questions/add/', admin_views.add_question, name='admin_add_question'),
    path('questions/<int:pk>/toggle/', admin_views.toggle_question, name='admin_toggle_question'),
    path('questions/<int:pk>/delete/', admin_views.delete_question, name='admin_delete_question'),
    path('questions/upload/', admin_views.bulk_upload, name='admin_bulk_upload'),
    path('questions/template/<str:fmt>/', admin_views.download_template, name='admin_download_template'),
    path('categories/', admin_views.admin_categories, name='admin_categories'),
    path('sessions/', admin_views.admin_sessions, name='admin_sessions'),
]
