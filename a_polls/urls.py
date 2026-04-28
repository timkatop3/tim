from django.urls import path
from . import views

urlpatterns = [
    path('',                               views.polls_list,          name='polls_list'),
    path('polls/<int:poll_id>/',           views.poll_page,           name='poll_run'),
    path('polls/<int:poll_id>/results/',   views.poll_results_page,   name='poll_results'),
    path('polls/create/',                  views.create_poll,          name='create_poll'),
    path('polls/<int:poll_id>/delete/',    views.delete_poll,          name='delete_poll'),
    path('polls/<int:poll_id>/toggle/',    views.toggle_poll_active,   name='toggle_poll_active'),

    path('api/polls/<int:poll_id>/start/',  views.api_start,  name='api_poll_start'),
    path('api/polls/<int:poll_id>/answer/', views.api_answer, name='api_poll_answer'),
]
