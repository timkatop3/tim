from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('error/404/', views.error_404, name='error_404'),
    path('error/403/', views.error_403, name='error_403'),
    path('error/500/', views.error_500, name='error_500'),
    path('error/502/', views.error_502, name='error_502'),
    path('error/503/', views.error_503, name='error_503'),
]