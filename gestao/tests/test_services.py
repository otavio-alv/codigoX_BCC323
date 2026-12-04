from datetime import timedelta

from django.http import Http404
from django.test import TestCase
from django.utils import timezone

from gestao import services
from trilha import services as trilha_services
from trilha.models import Pontuacao, Progresso
from trilha.tests.utils import criar_desafios

from .utils import criar_cenario


class AjustePontosTests(TestCase):
    """rn06 (motivo obrigatorio) e rn07 (total nunca negativo)."""

    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()
        cls.alice = cls.c["alunas"][0]

    def test_dar_pontos_com_motivo(self):
        pontuacao, limitado = services.ajustar_pontos(self.c["mentora"], self.alice.pk, 5, "Ajudou uma colega")
        self.assertFalse(limitado)
        self.assertEqual(pontuacao.origem, Pontuacao.Origem.MENTORA)
        self.assertEqual(pontuacao.mentora, self.c["mentora"])
        self.assertEqual(trilha_services.total_pontos(self.alice), 5)

    def test_motivo_e_obrigatorio(self):
        with self.assertRaises(services.AjusteInvalido):
            services.ajustar_pontos(self.c["mentora"], self.alice.pk, 5, "   ")
        self.assertFalse(Pontuacao.objects.exists())

    def test_valor_zero_nao_e_aceito(self):
        with self.assertRaises(services.AjusteInvalido):
            services.ajustar_pontos(self.c["mentora"], self.alice.pk, 0, "nada")

    def test_tirar_mais_do_que_tem_zera(self):
        services.ajustar_pontos(self.c["mentora"], self.alice.pk, 8, "bonus")
        pontuacao, limitado = services.ajustar_pontos(self.c["mentora"], self.alice.pk, -20, "ajuste")
        self.assertTrue(limitado)
        self.assertEqual(pontuacao.valor, -8)
        self.assertEqual(trilha_services.total_pontos(self.alice), 0)

    def test_tirar_de_quem_ja_tem_zero_e_recusado(self):
        with self.assertRaises(services.AjusteInvalido):
            services.ajustar_pontos(self.c["mentora"], self.alice.pk, -5, "ajuste")
        self.assertFalse(Pontuacao.objects.exists())

    def test_aluna_de_outra_turma_da_404(self):
        with self.assertRaises(Http404):
            services.ajustar_pontos(self.c["mentora"], self.c["aluna_de_fora"].pk, 5, "bonus")


class PainelDaTurmaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()
        cls.pre, _ = criar_desafios()

    def test_aluna_parada_ha_mais_de_7_dias(self):
        alice, bianca, clara = self.c["alunas"]
        agora = timezone.now()
        trilha_services.concluir_desafio(alice, self.pre[0])
        trilha_services.concluir_desafio(bianca, self.pre[0])
        Progresso.objects.filter(aluna=bianca).update(concluido_em=agora - timedelta(days=10))
        type(clara).objects.filter(pk=clara.pk).update(date_joined=agora - timedelta(days=8))

        dados = services.painel_da_turma(self.c["turma"], agora=agora)
        paradas = {a.first_name: a.parada for a in dados["alunas"]}
        self.assertEqual(paradas, {"Alice": False, "Bianca": True, "Clara": True})
        self.assertEqual(dados["total_paradas"], 2)

    def test_turma_de_outra_mentora_da_404(self):
        with self.assertRaises(Http404):
            services.turma_da_mentora(self.c["mentora"], self.c["outra_turma"].pk)
