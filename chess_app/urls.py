from django.urls import path
from django.contrib.auth import views as auth_views

from .views import (
    RegisterView, home_view, history_view, rules_view, about_view,
    match_menu_view, match_menu_data_view, match_detail_view, 
    match_update_view, make_move_view, send_match_request_view,
    handle_match_request_view, resign_match_view
)

urlpatterns = [
    # Home and basic pages
    path('', home_view, name='home'),
    path('about/', about_view, name='about'),
    path('rules/', rules_view, name='rules'),
    path('history/', history_view, name='history'),
    
    # Authentication
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='chess_app/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Match-related URLs
    path('match/', match_menu_view, name='match_menu'),
    path('match/data/', match_menu_data_view, name='match_menu_data'),
    path('match/<int:match_id>/', match_detail_view, name='match_detail'),
    path('match/<int:match_id>/update/', match_update_view, name='match_update'),
    path('match/move/', make_move_view, name='make_move'),
    path('match/resign/', resign_match_view, name='resign_match'),
    
    # Match request URLs
    path('match/request/<int:user_id>/', send_match_request_view, name='send_match_request'),
    path('match/handle-request/', handle_match_request_view, name='handle_match_request'),
]

