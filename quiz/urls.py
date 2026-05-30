from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('game/start/', views.start_game_view, name='start_game'),
    path('game/<uuid:session_id>/', views.game_view, name='game'),
    path('game/<uuid:session_id>/answer/', views.submit_answer_view, name='submit_answer'),
    path('game/<uuid:session_id>/result/', views.result_view, name='result'),
    path('api/session/<uuid:session_id>/question/', views.next_question_api, name='next_question'),
    path('leaderboard/', views.leaderboard_view, name='leaderboard'),
]
