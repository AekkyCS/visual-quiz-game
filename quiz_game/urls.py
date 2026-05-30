from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('admin-panel/', include('quiz.admin_urls')),
    path('', include('quiz.urls')),
]
