"""
Simple chess board representation for the Django chess app.
This module provides basic board state management without full chess rule validation.
"""

def get_initial_board():
    """Get the initial chess board position"""
    return {
        # White pieces (rank 1 and 2)
        'a1': '♖', 'b1': '♘', 'c1': '♗', 'd1': '♕', 'e1': '♔', 'f1': '♗', 'g1': '♘', 'h1': '♖',
        'a2': '♙', 'b2': '♙', 'c2': '♙', 'd2': '♙', 'e2': '♙', 'f2': '♙', 'g2': '♙', 'h2': '♙',
        
        # Empty squares (ranks 3-6)
        'a3': '', 'b3': '', 'c3': '', 'd3': '', 'e3': '', 'f3': '', 'g3': '', 'h3': '',
        'a4': '', 'b4': '', 'c4': '', 'd4': '', 'e4': '', 'f4': '', 'g4': '', 'h4': '',
        'a5': '', 'b5': '', 'c5': '', 'd5': '', 'e5': '', 'f5': '', 'g5': '', 'h5': '',
        'a6': '', 'b6': '', 'c6': '', 'd6': '', 'e6': '', 'f6': '', 'g6': '', 'h6': '',
        
        # Black pieces (rank 7 and 8)
        'a7': '♟', 'b7': '♟', 'c7': '♟', 'd7': '♟', 'e7': '♟', 'f7': '♟', 'g7': '♟', 'h7': '♟',
        'a8': '♜', 'b8': '♞', 'c8': '♝', 'd8': '♛', 'e8': '♚', 'f8': '♝', 'g8': '♞', 'h8': '♜',
    }


def get_board_from_moves(moves):
    """
    Apply a list of UCI moves to get the current board state.
    
    Args:
        moves: List of UCI move strings (e.g., ['e2e4', 'd7d5', ...])
    
    Returns:
        dict: Board dictionary with square names as keys and piece symbols as values
    """
    board = get_initial_board()
    print(f"DEBUG: Applying {len(moves)} moves: {moves}")
    
    for i, move in enumerate(moves):
        if len(move) >= 4:
            from_square = move[:2]
            to_square = move[2:4]
            promotion = move[4:] if len(move) > 4 else None
            
            # Move piece from source to destination
            if from_square in board:
                piece = board[from_square]
                print(f"DEBUG: Move {i+1}: {move} - Moving {piece} from {from_square} to {to_square}")
                board[from_square] = ''  # Clear source square
                
                # Handle promotion
                if promotion and piece in ['♙', '♟']:  # Pawn promotion
                    promotion_pieces = {
                        'q': '♕' if piece == '♙' else '♛',  # Queen
                        'r': '♖' if piece == '♙' else '♜',  # Rook
                        'b': '♗' if piece == '♙' else '♝',  # Bishop
                        'n': '♘' if piece == '♙' else '♞',  # Knight
                    }
                    board[to_square] = promotion_pieces.get(promotion, piece)
                    print(f"DEBUG: Promotion to {board[to_square]}")
                else:
                    board[to_square] = piece  # Normal move
            else:
                print(f"DEBUG: ERROR - No piece found at {from_square} for move {move}")
    
    return board


def board_to_template_format(board_dict, flipped=False):
    """
    Convert board dictionary to template format for Django rendering.
    
    Args:
        board_dict: Dictionary with square names as keys and pieces as values
        flipped: If True, return board from black's perspective (not implemented for simplicity)
    
    Returns:
        list: List of dictionaries representing board rows for template rendering
    """
    files = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    ranks = ['8', '7', '6', '5', '4', '3', '2', '1'] 
    
    board_rows = []
    
    for rank in ranks:
        row = {}
        for file in files:
            square = file + rank
            piece = board_dict.get(square, '')
            row[square] = piece if piece else '&nbsp;'
        board_rows.append(row)
    
    return board_rows


def is_valid_square(square):
    """Check if a square name is valid (e.g., 'e4', 'a1')"""
    if len(square) != 2:
        return False
    file, rank = square[0], square[1]
    return file in 'abcdefgh' and rank in '12345678'


def square_to_coords(square):
    """Convert square name to coordinates (file_index, rank_index)"""
    if not is_valid_square(square):
        return None
    file_index = ord(square[0]) - ord('a')  # 0-7
    rank_index = int(square[1]) - 1         # 0-7
    return (file_index, rank_index)


def coords_to_square(file_index, rank_index):
    """Convert coordinates to square name"""
    if not (0 <= file_index <= 7 and 0 <= rank_index <= 7):
        return None
    file = chr(ord('a') + file_index)
    rank = str(rank_index + 1)
    return file + rank
