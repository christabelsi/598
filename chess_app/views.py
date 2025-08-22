from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.sessions.models import Session
from django.utils import timezone
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from django.views.generic import CreateView
from django.urls import reverse_lazy
from django.contrib import messages

from .models import ChessMatch, MatchRequest, MoveRecord
from .forms import CustomUserCreationForm, MoveForm
from .utils import (
    get_board_data, is_valid_move_format, 
    get_simple_game_status, is_player_turn
)


class RegisterView(CreateView):
    """User registration view"""
    form_class = CustomUserCreationForm
    template_name = 'chess_app/register.html'
    success_url = reverse_lazy('login')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Account created successfully! You can now log in.')
        return response


def home_view(request):
    """Home page view with routing logic"""
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Check if user has an active match
    active_match = ChessMatch.objects.filter(
        Q(challenger=request.user) | Q(opponent=request.user),
        match_status='ongoing'
    ).first()
    
    if active_match:
        return redirect('match_detail', match_id=active_match.id)
    
    # Otherwise, show the match menu
    return redirect('match_menu')


def about_view(request):
    """About page view"""
    return render(request, 'chess_app/about.html')


def rules_view(request):
    """Chess rules view"""
    return render(request, 'chess_app/rules.html')


def history_view(request):
    """Game history view"""
    if not request.user.is_authenticated:
        return render(request, 'chess_app/history.html')
    
    # Get user's matches
    matches = ChessMatch.objects.filter(
        Q(challenger=request.user) | Q(opponent=request.user)
    ).select_related('challenger', 'opponent').order_by('-date_created')
    
    # Calculate statistics
    stats = {
        'total': matches.count(),
        'wins': 0,
        'losses': 0,
        'draws': 0
    }
    
    for match in matches:
        if match.challenger == request.user:
            if match.challenger_outcome == 'victory':
                stats['wins'] += 1
            elif match.challenger_outcome == 'defeat':
                stats['losses'] += 1
            elif match.challenger_outcome == 'draw':
                stats['draws'] += 1
        else:
            if match.opponent_outcome == 'victory':
                stats['wins'] += 1
            elif match.opponent_outcome == 'defeat':
                stats['losses'] += 1
            elif match.opponent_outcome == 'draw':
                stats['draws'] += 1
    
    context = {
        'matches': matches,
        'stats': stats
    }
    
    return render(request, 'chess_app/history.html', context)


# ==================== MATCH VIEWS ====================

@login_required
def match_menu_view(request):
    """Main match menu with two-column layout"""
    # Get active users (excluding current user)
    active_sessions = Session.objects.filter(expire_date__gte=timezone.now())
    active_user_ids = []
    
    for session in active_sessions:
        session_data = session.get_decoded()
        user_id = session_data.get('_auth_user_id')
        if user_id:
            active_user_ids.append(user_id)
    
    # Exclude users who are already in a game and the current user
    users_in_games = ChessMatch.objects.filter(
        match_status='ongoing'
    ).values_list('challenger_id', 'opponent_id')
    
    excluded_user_ids = {request.user.id}
    for challenger_id, opponent_id in users_in_games:
        excluded_user_ids.add(challenger_id)
        if opponent_id:
            excluded_user_ids.add(opponent_id)
    
    available_users = User.objects.filter(
        id__in=active_user_ids
    ).exclude(id__in=excluded_user_ids)
    
    # Get user's match history
    matches = ChessMatch.objects.filter(
        Q(challenger=request.user) | Q(opponent=request.user)
    ).order_by('-date_created')[:10]
    
    # Get pending match requests
    pending_requests = MatchRequest.objects.filter(
        (Q(sender=request.user) | Q(receiver=request.user)),
        status='pending'
    ).select_related('sender', 'receiver')
    
    context = {
        'available_users': available_users,
        'matches': matches,
        'pending_requests': pending_requests,
    }
    
    return render(request, 'chess_app/match_menu.html', context)


@login_required
def match_menu_data_view(request):
    """AJAX endpoint for real-time match menu updates"""
    # Check if user has an active match
    active_match = ChessMatch.objects.filter(
        Q(challenger=request.user) | Q(opponent=request.user),
        match_status='ongoing'
    ).first()
    
    if active_match:
        return JsonResponse({'redirect': True, 'match_id': active_match.id})
    
    # Get active users (same logic as match_menu_view)
    active_sessions = Session.objects.filter(expire_date__gte=timezone.now())
    active_user_ids = []
    
    for session in active_sessions:
        session_data = session.get_decoded()
        user_id = session_data.get('_auth_user_id')
        if user_id:
            active_user_ids.append(user_id)
    
    users_in_games = ChessMatch.objects.filter(
        match_status='ongoing'
    ).values_list('challenger_id', 'opponent_id')
    
    excluded_user_ids = {request.user.id}
    for challenger_id, opponent_id in users_in_games:
        excluded_user_ids.add(challenger_id)
        if opponent_id:
            excluded_user_ids.add(opponent_id)
    
    available_users = User.objects.filter(
        id__in=active_user_ids
    ).exclude(id__in=excluded_user_ids)
    
    # Get match history
    matches = ChessMatch.objects.filter(
        Q(challenger=request.user) | Q(opponent=request.user)
    ).select_related('challenger', 'opponent').order_by('-date_created')
    
    match_data = []
    for match in matches:
        match_data.append({
            'id': match.id,
            'status': match.match_status,
            'challenger': match.challenger.username,
            'opponent': match.opponent.username if match.opponent else 'Waiting',
            'total_moves': match.total_moves,
            'challenger_outcome': match.challenger_outcome or 'Pending',
            'opponent_outcome': match.opponent_outcome or 'Pending',
            'user': request.user.username
        })
    
    # Get pending requests
    pending_requests = MatchRequest.objects.filter(
        (Q(sender=request.user) | Q(receiver=request.user)),
        status='pending'
    ).select_related('sender', 'receiver')
    
    request_data = []
    for req in pending_requests:
        request_data.append({
            'id': req.id,
            'sender': req.sender.username,
            'receiver': req.receiver.username,
            'created_at': req.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_sender': req.sender == request.user
        })
    
    return JsonResponse({
        'active_users': list(available_users.values('id', 'username')),
        'matches': match_data,
        'match_requests': request_data
    })


@login_required
def match_detail_view(request, match_id):
    """View for active chess match"""
    match = get_object_or_404(ChessMatch, id=match_id)
    
    # Check if user is part of this match
    if request.user not in [match.challenger, match.opponent]:
        messages.error(request, "You are not part of this match.")
        return redirect('home')
    
    # Get board data (same for both players for simplicity)
    board_data = get_board_data(match, flipped=False)
    
    # Get game status
    game_status = get_simple_game_status(match)
    
    # Check if it's the user's turn
    user_turn = is_player_turn(match, request.user)
    
    context = {
        'match': match,
        'board_data': board_data,
        'game_status': game_status,
        'user_turn': user_turn,
        'move_form': MoveForm(),
    }
    
    return render(request, 'chess_app/match_detail.html', context)


@login_required
def match_update_view(request, match_id):
    """AJAX endpoint for match state updates"""
    match = get_object_or_404(ChessMatch, id=match_id)
    
    # Check if user is part of this match
    if request.user not in [match.challenger, match.opponent]:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Get latest move
    latest_move = MoveRecord.objects.filter(match=match).order_by('-move_sequence').first()
    
    # Check if match is finished
    if match.match_status == 'finished':
        if match.challenger_outcome == 'victory':
            winner = match.challenger
        elif match.opponent_outcome == 'victory':
            winner = match.opponent
        else:
            winner = None
        
        message = f"Game Over! {winner.username} has won!" if winner else "Game ended in a draw!"
        
        return JsonResponse({
            'status': 'finished',
            'redirect': True,
            'redirect_url': '/match/',
            'message': message
        })
    
    # Get board data (same for both players for simplicity)
    board_data = get_board_data(match, flipped=False)
    
    # Get game status
    game_status = get_simple_game_status(match)
    
    return JsonResponse({
        'status': match.match_status,
        'move_count': match.total_moves,
        'current_turn': game_status.get('current_turn', 'Unknown'),
        'latest_move': latest_move.move_uci_notation if latest_move else None,
        'board_data': board_data,
        'redirect': False,
        'message': game_status.get('message', '')
    })


@login_required
@require_POST
def make_move_view(request):
    """Handle chess move submission"""
    match_id = request.POST.get('match_id')
    move_str = request.POST.get('move', '').strip().lower()
    
    try:
        match = ChessMatch.objects.get(id=match_id)
    except ChessMatch.DoesNotExist:
        return JsonResponse({'error': 'Match not found'}, status=404)
    
    # Check if user is part of this match
    if request.user not in [match.challenger, match.opponent]:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Check if it's the user's turn
    if not is_player_turn(match, request.user):
        return JsonResponse({'error': 'Not your turn'}, status=400)
    
    # Validate move format only (not chess legality)
    if not is_valid_move_format(move_str):
        return JsonResponse({'error': 'Invalid move format. Use format like e2e4'}, status=400)
    
    # Update match state - increment move count and switch turns
    match.total_moves += 1
    match.switch_turn()
    match.save()
    
    # Record the move (this is how we track the game state)
    MoveRecord.objects.create(
        match=match,
        player=request.user,
        move_sequence=match.total_moves,
        move_uci_notation=move_str
    )
    
    # Get updated board data (same for both players for simplicity)
    board_data = get_board_data(match, flipped=False)
    
    # Get simple game status (no checkmate/stalemate checking)
    game_status = get_simple_game_status(match)
    
    return JsonResponse({
        'success': True,
        'board_data': board_data,
        'game_status': game_status
    })


@login_required
@require_POST
def send_match_request_view(request, user_id):
    """Send a match request to another user"""
    try:
        receiver = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'User not found'}, status=404)
    
    # Check for existing request
    existing_request = MatchRequest.objects.filter(
        sender=request.user,
        receiver=receiver
    ).first()
    
    if existing_request and existing_request.status == 'pending':
        return JsonResponse({
            'status': 'error',
            'message': 'You already have a pending request to this player'
        })
    
    # Check for reverse request
    reverse_request = MatchRequest.objects.filter(
        sender=receiver,
        receiver=request.user,
        status='pending'
    ).first()
    
    if reverse_request:
        return JsonResponse({
            'status': 'error',
            'message': 'This player has already sent you a request'
        })
    
    # Check if either user has an active match
    active_match = ChessMatch.objects.filter(
        (Q(challenger=request.user) | Q(opponent=request.user) |
         Q(challenger=receiver) | Q(opponent=receiver)),
        match_status='ongoing'
    ).first()
    
    if active_match:
        return JsonResponse({
            'status': 'error',
            'message': 'One of you already has an active match'
        })
    
    # Create or update request
    if existing_request:
        existing_request.status = 'pending'
        existing_request.save()
        match_request = existing_request
    else:
        match_request = MatchRequest.objects.create(
            sender=request.user,
            receiver=receiver,
            status='pending'
        )
    
    return JsonResponse({
        'status': 'success',
        'message': f'Match request sent to {receiver.username}',
        'request_id': match_request.id
    })


@login_required
@require_POST
def handle_match_request_view(request):
    """Handle match request (accept, decline, revoke)"""
    request_id = request.POST.get('request_id')
    action = request.POST.get('action')  # 'accept', 'decline', or 'revoke'
    
    try:
        match_request = MatchRequest.objects.get(id=request_id)
    except MatchRequest.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Request not found'}, status=404)
    
    # Verify authorization
    if action == 'revoke' and request.user != match_request.sender:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)
    if action in ['accept', 'decline'] and request.user != match_request.receiver:
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)
    
    # Only allow actions on pending requests
    if match_request.status != 'pending':
        return JsonResponse({
            'status': 'error',
            'message': f'Cannot {action} a request that is already {match_request.status}'
        })
    
    if action == 'accept':
        # Create the chess match
        new_match = ChessMatch.objects.create(
            challenger=match_request.sender,
            opponent=match_request.receiver,
            match_status='ongoing'
        )
        
        match_request.status = 'accepted'
        match_request.save()
        
        return JsonResponse({
            'status': 'success',
            'message': 'Match request accepted',
            'match_id': new_match.id
        })
    
    elif action == 'decline':
        match_request.status = 'declined'
        match_request.save()
        return JsonResponse({
            'status': 'success',
            'message': 'Match request declined'
        })
    
    elif action == 'revoke':
        match_request.status = 'revoked'
        match_request.save()
        return JsonResponse({
            'status': 'success',
            'message': 'Match request revoked'
        })
    
    return JsonResponse({'status': 'error', 'message': 'Invalid action'}, status=400)


@login_required
@require_POST
def resign_match_view(request):
    """Handle match resignation"""
    match_id = request.POST.get('match_id')
    
    try:
        match = ChessMatch.objects.get(id=match_id)
    except ChessMatch.DoesNotExist:
        return JsonResponse({'error': 'Match not found'}, status=404)
    
    # Check if user is part of this match
    if request.user not in [match.challenger, match.opponent]:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Determine winner (the other player)
    if request.user == match.challenger:
        winner = match.opponent
    else:
        winner = match.challenger
    
    # Update match
    match.declare_winner(winner)
    
    return JsonResponse({
        'success': True,
        'status': 'finished',
        'redirect': True,
        'redirect_url': '/match/',
        'message': f'{request.user.username} has resigned. {winner.username} wins!'
    })
