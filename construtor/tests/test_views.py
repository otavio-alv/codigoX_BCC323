import json

from django.test import TestCase
from django.urls import reverse

from contas.models import Usuaria
from trilha.models import Desafio, Etapa, Progresso, Pontuacao


class TestRotasConstrutor(TestCase):
    def setUp(self):
        self.aluna = Usuaria.objects.create_user(
            email="aluna_teste@example.com",
            password="senha-teste-123",
            perfil=Usuaria.Perfil.ALUNA,
        )

        self.desafio = Desafio.objects.create(
            etapa=Etapa.PRE_TRILHA,
            tipo=Desafio.Tipo.CONSTRUCAO,
            ordem=1,
            titulo="Desafio de teste",
            descricao="Desafio criado para testes.",
            criterios=[],
            pontos=10,
        )

        self.client.force_login(self.aluna)

    def test_abrir_editor(self):
        resposta = self.client.get(
            reverse("construtor:editor", args=[self.desafio.pk])
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("dados_editor", resposta.context)

    def test_salvar_tela(self):
        resposta = self.client.post(
            reverse("construtor:salvar", args=[self.desafio.pk]),
            data=json.dumps({"componentes": []}),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.json()["ok"])

    def test_concluir_desafio(self):
        resposta = self.client.post(
            reverse("construtor:concluir", args=[self.desafio.pk]),
            data=json.dumps({"componentes": []}),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.json()["ok"])
        self.assertTrue(
            Progresso.objects.filter(
                aluna=self.aluna,
                desafio=self.desafio,
            ).exists()
        )
        self.assertTrue(
            Pontuacao.objects.filter(
                aluna=self.aluna,
                origem=Pontuacao.Origem.DESAFIO,
            ).exists()
        )
