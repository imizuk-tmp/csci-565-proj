from django.urls import path

from . import views

app_name = "game"
urlpatterns = [
    path("", views.play, name="play"),
    path("roll/", views.roll, name="roll"),
    path("act/", views.act, name="act"),
    path("buy/", views.buy, name="buy"),
    path("upgrade/", views.upgrade, name="upgrade"),
    path("new/", views.new_game, name="new"),
]
