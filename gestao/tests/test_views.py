from django.test import TestCase
from django.urls import reverse

from trilha import services as trilha_services

from .utils import criar_cenario


class PainelMentoraViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()

    def test_deslogada_vai_para_o_login(self):
        resposta = self.client.get(reverse("gestao:inicio"))
        self.assertRedirects(resposta, "/login/?next=/mentora/")

    def test_aluna_recebe_403(self):
        self.client.force_login(self.c["alunas"][0])
        self.assertEqual(self.client.get(reverse("gestao:inicio")).status_code, 403)

    def test_mentora_ve_so_as_suas_turmas(self):
        self.client.force_login(self.c["mentora"])
        resposta = self.client.get(reverse("gestao:inicio"))
        self.assertContains(resposta, "Turma A")
        self.assertNotContains(resposta, "Turma B")

    def test_pagina_da_turma(self):
        self.client.force_login(self.c["mentora"])
        resposta = self.client.get(reverse("gestao:turma", args=[self.c["turma"].pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Alice")
        self.assertNotContains(resposta, "Gabi")

    def test_turma_de_outra_mentora_da_404(self):
        self.client.force_login(self.c["mentora"])
        resposta = self.client.get(reverse("gestao:turma", args=[self.c["outra_turma"].pk]))
        self.assertEqual(resposta.status_code, 404)


class AjustePontosViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()
        cls.alice = cls.c["alunas"][0]

    def setUp(self):
        self.client.force_login(self.c["mentora"])

    def post(self, **dados):
        base = {"turma": self.c["turma"].pk, "aluna": self.alice.pk, "valor": 5, "motivo": "Ajudou"}
        base.update(dados)
        return self.client.post(reverse("gestao:pontos"), base, follow=True)

    def test_ajuste_valido(self):
        resposta = self.post()
        self.assertRedirects(resposta, reverse("gestao:turma", args=[self.c["turma"].pk]))
        self.assertContains(resposta, "Alice ganhou 5 pontos")
        self.assertEqual(trilha_services.total_pontos(self.alice), 5)

    def test_sem_motivo_mostra_erro(self):
        resposta = self.post(motivo="")
        self.assertContains(resposta, "obrigatório")
        self.assertEqual(trilha_services.total_pontos(self.alice), 0)

    def test_aluna_de_outra_turma_e_recusada(self):
        self.post(aluna=self.c["aluna_de_fora"].pk)
        self.assertEqual(trilha_services.total_pontos(self.c["aluna_de_fora"]), 0)

    def test_limite_em_zero_avisa(self):
        self.post(valor=3)
        resposta = self.post(valor=-10)
        self.assertContains(resposta, "não pode ficar negativo")
        self.assertEqual(trilha_services.total_pontos(self.alice), 0)

    def test_get_nao_e_permitido(self):
        self.assertEqual(self.client.get(reverse("gestao:pontos")).status_code, 405)

    def test_aluna_nao_ajusta_pontos(self):
        self.client.force_login(self.alice)
        resposta = self.client.post(
            reverse("gestao:pontos"),
            {"turma": self.c["turma"].pk, "aluna": self.alice.pk, "valor": 50, "motivo": "eu mesma"},
        )
        self.assertEqual(resposta.status_code, 403)
        self.assertEqual(trilha_services.total_pontos(self.alice), 0)
