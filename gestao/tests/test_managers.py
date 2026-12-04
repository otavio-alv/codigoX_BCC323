from django.test import TestCase

from gestao.managers import alunas_com_progresso
from gestao.models import Turma, TurmaUsuaria
from trilha import services as trilha_services
from trilha.models import Pontuacao, Simulador
from trilha.tests.utils import criar_desafios

from .utils import criar_cenario


class ManagersTests(TestCase):
    """rn08: cada mentora so enxerga as turmas em que esta vinculada."""

    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()

    def test_mentora_ve_so_a_sua_turma(self):
        self.assertEqual(list(Turma.objects.da_mentora(self.c["mentora"])), [self.c["turma"]])
        self.assertEqual(list(Turma.objects.da_mentora(self.c["outra_mentora"])), [self.c["outra_turma"]])

    def test_aluna_vinculada_nao_conta_como_mentora(self):
        self.assertFalse(Turma.objects.da_mentora(self.c["alunas"][0]).exists())

    def test_contagem_de_alunas_nao_conta_a_mentora(self):
        turma = Turma.objects.da_mentora(self.c["mentora"]).com_contagem().get()
        self.assertEqual(turma.total_alunas, 3)

    def test_arquivada_some_das_ativas(self):
        Turma.objects.filter(pk=self.c["turma"].pk).update(arquivada=True)
        self.assertFalse(Turma.objects.da_mentora(self.c["mentora"]).ativas().exists())

    def test_vinculos_das_alunas_da_mentora(self):
        emails = set(
            TurmaUsuaria.objects.da_mentora(self.c["mentora"]).values_list("usuaria__email", flat=True)
        )
        self.assertEqual(emails, {"aluna1@exemplo.org", "aluna2@exemplo.org", "aluna3@exemplo.org"})

    def test_com_alunas_traz_tudo_de_uma_vez(self):
        with self.assertNumQueries(2):
            turmas = list(Turma.objects.da_mentora(self.c["mentora"]).com_alunas())
            nomes = [v.usuaria.first_name for v in turmas[0].vinculos_alunas]
        self.assertEqual(nomes, ["Alice", "Bianca", "Clara"])


class AlunasComProgressoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()
        cls.pre, _ = criar_desafios()
        cls.atalhos = Simulador.objects.get(tipo="atalhos")
        alice, bianca, _ = cls.c["alunas"]
        for desafio in cls.pre[:2]:
            trilha_services.concluir_desafio(alice, desafio)
        trilha_services.concluir_simulador(alice, cls.atalhos)
        trilha_services.concluir_desafio(bianca, cls.pre[0])
        Pontuacao.objects.create(aluna=bianca, valor=-3, motivo="teste", origem="mentora")

    def test_numeros_de_cada_aluna(self):
        alunas = {a.first_name: a for a in alunas_com_progresso(self.c["turma"])}
        self.assertEqual(set(alunas), {"Alice", "Bianca", "Clara"})
        self.assertEqual(alunas["Alice"].desafios_feitos, 2)
        self.assertEqual(alunas["Alice"].simuladores_feitos, 1)
        self.assertEqual(alunas["Alice"].pontos, 25)
        self.assertEqual(alunas["Bianca"].pontos, 7)
        self.assertEqual(alunas["Clara"].pontos, 0)
        self.assertIsNone(alunas["Clara"].ultimo_avanco)

    def test_uma_consulta_so_para_a_turma_inteira(self):
        with self.assertNumQueries(1):
            list(alunas_com_progresso(self.c["turma"]))
