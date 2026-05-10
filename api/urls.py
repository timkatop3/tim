from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TestViewSet, MyAttemptsViewSet
from . import views
from a_polls.views import api_start as poll_start, api_answer as poll_answer

router = DefaultRouter()
router.register(r'tests', TestViewSet, basename='test')
router.register(r'attempts', MyAttemptsViewSet, basename='attempt')

urlpatterns = [
    path('', include(router.urls)),

    # Stats & home
    path('stats/',   views.stats_view,        name='api-stats'),
    path('popular/', views.popular_tests_view, name='api-popular-tests'),

    # Tests
    path('test/create/', views.create_test_api_view, name='api-test-create'),
    path('test/result/<int:id>/',          views.api_result,   name='api-test-result'),
    path('tests/<int:test_id>/start/',     views.api_start,    name='api-test-start'),
    path('tests/<int:test_id>/answer/',    views.api_answer,   name='api-test-answer'),

    # Polls
    path('polls/',                         views.polls_list_view,   name='api-polls-list'),
    path('polls/create/',                   views.create_poll_api_view, name='api-poll-create'),
    path('polls/<int:poll_id>/',           views.poll_detail_view,  name='api-poll-detail'),
    path('polls/<int:poll_id>/start/',     poll_start,              name='api-poll-start'),
    path('polls/<int:poll_id>/answer/',    poll_answer,             name='api-poll-answer'),
    path('polls/<int:poll_id>/results/',  views.poll_results_view, name='api-poll-results'),
    path('polls/<int:poll_id>/toggle/',   views.poll_toggle_view,  name='api-poll-toggle'),
    path('polls/<int:poll_id>/delete/',   views.poll_delete_view,  name='api-poll-delete'),

    # Auth
    path('auth/login/',    views.login_api_view,    name='api-login'),
    path('auth/refresh/',  views.refresh_api_view,  name='api-refresh'),
    path('auth/register/', views.register_api_view, name='api-register'),
    path('auth/logout/',   views.logout_api_view,   name='api-logout'),

    # Profile
    path('profile/', views.profile_api_view, name='api-profile'),
]