from django.urls import path
from . import views

urlpatterns = [
    # Страницы
    path('', views.tests_list, name='tests_list'),
    path('test/<int:test_id>/', views.test_page, name='test_run'),
    path('test/<int:attempt_id>/result/', views.test_result_page, name='test_result'),
    path('create/', views.create_test, name='create_test'),
    path('delete/<int:test_id>/', views.delete_test, name='delete_test'),

    # API (только POST, CSRF-защищены)
    path('api/test/<int:test_id>/start/', views.api_start, name='api_test_start'),
    path('api/test/<int:test_id>/answer/', views.api_answer, name='api_test_answer'),
]
