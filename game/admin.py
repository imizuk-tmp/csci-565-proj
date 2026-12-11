from django.contrib import admin

from .models import GameResult, Room, Seat

admin.site.register(GameResult)
admin.site.register(Room)
admin.site.register(Seat)
