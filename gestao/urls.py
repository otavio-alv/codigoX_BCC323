from django.urls import path

from . import views

app_name = "gestao"

urlpatterns = [
    path("mentora/", views.inicio, name="inicio"),
    path("mentora/turmas/<int:pk>/", views.turma, name="turma"),
    path("mentora/pontos/", views.pontos, name="pontos"),
]
