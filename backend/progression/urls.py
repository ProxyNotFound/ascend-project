from django.urls import path

from . import views

app_name = "progression"

urlpatterns = [
    path("", views.ProgressionView.as_view(), name="overview"),
    path("quests/new/", views.QuestCreateView.as_view(), name="quest_create"),
    path("quests/<int:pk>/edit/", views.QuestUpdateView.as_view(), name="quest_update"),
    path("quests/<int:pk>/delete/", views.QuestDeleteView.as_view(), name="quest_delete"),
    path("quests/<int:pk>/complete/", views.quest_complete, name="quest_complete"),
]
