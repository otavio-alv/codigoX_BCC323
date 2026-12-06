from django.urls import path

from . import views

app_name = "inscricoes"

urlpatterns = [
    path("inscricao/", views.inscricao, name="inscricao"),
    path("inscricao/status/", views.status, name="status"),
    path("mentora/candidaturas/", views.lista_mentora, name="lista_mentora"),
    path("mentora/candidaturas/<int:pk>/", views.detalhe_mentora, name="detalhe_mentora"),
]
