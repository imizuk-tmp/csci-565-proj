from django.urls import path

from . import online, views

app_name = "game"
urlpatterns = [
    path("", views.play, name="play"),
    path("online/", online.lobby, name="lobby"),
    path("online/new/", online.create_room, name="create_room"),
    path("online/<str:code>/", online.room, name="room"),
    path("roll/", views.roll, name="roll"),
    path("act/", views.act, name="act"),
    path("buy/", views.buy, name="buy"),
    path("upgrade/", views.upgrade, name="upgrade"),
    path("new/", views.new_game, name="new"),
]
