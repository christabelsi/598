from django.contrib import admin
from .models import ChessMatch, MatchRequest, MoveRecord


@admin.register(MatchRequest)
class MatchRequestAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('sender__username', 'receiver__username')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(ChessMatch)
class ChessMatchAdmin(admin.ModelAdmin):
    list_display = ('id', 'challenger', 'opponent', 'match_status', 'current_turn', 'total_moves', 'date_created')
    list_filter = ('match_status', 'current_turn', 'date_created')
    search_fields = ('challenger__username', 'opponent__username')
    readonly_fields = ('date_created', 'date_updated')


@admin.register(MoveRecord)
class MoveRecordAdmin(admin.ModelAdmin):
    list_display = ('match', 'player', 'move_sequence', 'move_uci_notation', 'timestamp')
    list_filter = ('timestamp',)
    search_fields = ('match__id', 'player__username', 'move_uci_notation')
    readonly_fields = ('timestamp',)