from .simple_board import get_board_from_moves, board_to_template_format


def get_board_data(match, flipped=False):
    """
    Get board data for template rendering from match moves
    flipped: True for black player perspective
    """
    # Get all moves for this match in order
    moves = list(match.move_records.all().order_by('move_sequence').values_list('move_uci_notation', flat=True))
    
    # Get current board state from moves
    board_dict = get_board_from_moves(moves)
    
    # Convert to template format
    return board_to_template_format(board_dict, flipped=flipped)


def is_valid_move_format(move_str):
    """
    Check if a move string is in valid UCI format (e.g., "e2e4", "e7e8q")
    """
    if not move_str or len(move_str) < 4 or len(move_str) > 5:
        return False
    
    # Check first coordinate (from)
    if not (move_str[0] in 'abcdefgh' and move_str[1] in '12345678'):
        return False
    
    # Check second coordinate (to)
    if not (move_str[2] in 'abcdefgh' and move_str[3] in '12345678'):
        return False
    
    # Check promotion piece if provided
    if len(move_str) == 5:
        if move_str[4] not in 'qrbn':
            return False
    
    return True


def get_simple_game_status(match):
    """
    Simple game status - only checks if game is ongoing or finished by resignation
    No chess rule checking for checkmate/stalemate
    """
    if match.match_status == 'finished':
        return {
            'status': 'finished',
            'result': 'resignation',
            'winner': None,  # Will be determined by who resigned
            'message': 'Game ended by resignation'
        }
    else:
        # Simple turn determination from current_turn field
        current_turn = "White" if match.current_turn == 'white' else "Black"
        return {
            'status': 'ongoing',
            'result': None,
            'winner': None,
            'current_turn': current_turn,
            'message': f"{current_turn} to move"
        }


def is_player_turn(match, user):
    """
    Check if it's the given user's turn in the match
    """
    if match.current_turn == 'white':
        return user == match.challenger  # Challenger is always white
    else:
        return user == match.opponent    # Opponent is always black

