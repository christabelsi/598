from django.db import models
from django.contrib.auth.models import User


class MatchRequest(models.Model):
    """Model to handle match requests between users"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('revoked', 'Revoked'),
    ]

    sender = models.ForeignKey(User, related_name='sent_requests', on_delete=models.CASCADE)
    receiver = models.ForeignKey(User, related_name='received_requests', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [['sender', 'receiver']]
        
    def __str__(self):
        return f"{self.sender.username}'s request to {self.receiver.username} - {self.status}"


class ChessMatch(models.Model):
    """Model to represent a chess match between two players"""
    GAME_STATUS_OPTIONS = [
        ('ongoing', 'Ongoing'),
        ('finished', 'Finished'),
    ]
    
    RESULT_OPTIONS = [
        ('victory', 'Victory'),
        ('defeat', 'Defeat'),
        ('draw', 'Draw'),
    ]

    challenger = models.ForeignKey(User, related_name='matches_as_challenger', on_delete=models.CASCADE)
    opponent = models.ForeignKey(User, related_name='matches_as_opponent', on_delete=models.CASCADE, null=True, blank=True)
    match_status = models.CharField(max_length=20, choices=GAME_STATUS_OPTIONS, default='ongoing')
    challenger_outcome = models.CharField(max_length=20, choices=RESULT_OPTIONS, null=True, blank=True)
    opponent_outcome = models.CharField(max_length=20, choices=RESULT_OPTIONS, null=True, blank=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    total_moves = models.IntegerField(default=0)
    match_request = models.OneToOneField(MatchRequest, on_delete=models.SET_NULL, null=True, blank=True)
    current_turn = models.CharField(max_length=5, choices=[('white', 'White'), ('black', 'Black')], default='white')

    def __str__(self):
        return f"Match between {self.challenger.username} and {self.opponent.username if self.opponent else 'waiting for opponent'}"

    def declare_winner(self, winning_player):
        """Declare a winner for the match"""
        if self.match_status == 'finished':
            return

        self.match_status = 'finished'
        if winning_player == self.challenger:
            self.challenger_outcome = 'victory'
            self.opponent_outcome = 'defeat'
        else:
            self.challenger_outcome = 'defeat'
            self.opponent_outcome = 'victory'
        self.save()

    def declare_draw(self):
        """Declare the match as a draw"""
        if self.match_status == 'finished':
            return

        self.match_status = 'finished'
        self.challenger_outcome = 'draw'
        self.opponent_outcome = 'draw'
        self.save()

    def get_current_player(self):
        """Return the User object of the player whose turn it is"""
        if self.current_turn == 'white':
            return self.challenger  # Challenger is always white
        else:
            return self.opponent    # Opponent is always black

    def is_players_turn(self, user):
        """Check if it's the given user's turn"""
        return user == self.get_current_player()

    def switch_turn(self):
        """Switch the turn to the other player"""
        self.current_turn = 'black' if self.current_turn == 'white' else 'white'
        self.save()


class MoveRecord(models.Model):
    """Model to record individual moves in a chess match"""
    match = models.ForeignKey(ChessMatch, related_name='move_records', on_delete=models.CASCADE)
    player = models.ForeignKey(User, on_delete=models.CASCADE)
    move_sequence = models.IntegerField()
    move_uci_notation = models.CharField(max_length=10)  # UCI notation like "e2e4"
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [['match', 'move_sequence']]
        ordering = ['move_sequence']

    def __str__(self):
        return f"Move {self.move_sequence} by {self.player.username}: {self.move_uci_notation}"