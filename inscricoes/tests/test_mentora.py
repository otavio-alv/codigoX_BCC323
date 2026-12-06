from unittest import mock

from django.test import TestCase
from django.urls import reverse

from contas.models import Usuaria
from gestao.models import TurmaUsuaria
from gestao.tests.utils import criar_cenario
from inscricoes import services
from inscricoes.models import Candidatura


def candidatura(**campos):
    dados = {"nome": "Marina Duarte", "idade": 19, "escola": "IFMG", "cidade": "Ouro Preto", "carta": "Oi"}
    dados.update(campos)
    return Candidatura.objects.create(**dados)


class CriarContaServiceTests(TestCase):
    """rn09: so candidatura aprovada gera conta de aluna."""

    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()

    def test_pendente_nao_gera_conta(self):
        cand = candidatura()
        with self.assertRaises(services.ContaNaoPermitida):
            services.criar_conta(self.c["mentora"], cand, "marina@exemplo.org", self.c["turma"])
        self.assertFalse(Usuaria.objects.filter(email="marina@exemplo.org").exists())

    @mock.patch("inscricoes.services.gerar_senha", return_value="sol-mar-1234")
    def test_aprovada_gera_conta_de_aluna_na_turma(self, _):
        cand = candidatura(status=Candidatura.Status.APROVADA)
        aluna, senha = services.criar_conta(self.c["mentora"], cand, " Marina@Exemplo.org ", self.c["turma"])
        self.assertEqual(senha, "sol-mar-1234")
        self.assertEqual(aluna.email, "marina@exemplo.org")
        self.assertEqual((aluna.first_name, aluna.last_name), ("Marina", "Duarte"))
        self.assertTrue(aluna.eh_aluna)
        self.assertTrue(aluna.check_password("sol-mar-1234"))
        self.assertTrue(TurmaUsuaria.objects.filter(turma=self.c["turma"], usuaria=aluna, papel="aluna").exists())
        cand.refresh_from_db()
        self.assertEqual(cand.conta, aluna)

    def test_nao_cria_duas_contas(self):
        cand = candidatura(status=Candidatura.Status.APROVADA)
        services.criar_conta(self.c["mentora"], cand, "marina@exemplo.org", self.c["turma"])
        with self.assertRaises(services.ContaNaoPermitida):
            services.criar_conta(self.c["mentora"], cand, "outra@exemplo.org", self.c["turma"])

    def test_email_repetido(self):
        cand = candidatura(status=Candidatura.Status.APROVADA)
        with self.assertRaises(services.ContaNaoPermitida):
            services.criar_conta(self.c["mentora"], cand, "aluna1@exemplo.org", self.c["turma"])

    def test_turma_de_outra_mentora(self):
        cand = candidatura(status=Candidatura.Status.APROVADA)
        with self.assertRaises(services.ContaNaoPermitida):
            services.criar_conta(self.c["mentora"], cand, "marina@exemplo.org", self.c["outra_turma"])

    def test_com_conta_nao_volta_a_pendente(self):
        cand = candidatura(status=Candidatura.Status.APROVADA)
        services.criar_conta(self.c["mentora"], cand, "marina@exemplo.org", self.c["turma"])
        with self.assertRaises(services.ContaNaoPermitida):
            services.avaliar(self.c["mentora"], cand, Candidatura.Status.PENDENTE, "")

    def test_filtros_da_lista(self):
        candidatura(nome="Larissa", cidade="Mariana")
        candidatura(nome="Nathália", cidade="Itabirito", status=Candidatura.Status.RECUSADA)
        self.assertEqual([c.nome for c in services.listar(cidade="mari")], ["Larissa"])
        self.assertEqual([c.nome for c in services.listar(status="recusada")], ["Nathália"])
        self.assertEqual([c.nome for c in services.listar(busca="lari")], ["Larissa"])


class CandidaturasViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.c = criar_cenario()
        cls.cand = candidatura()

    def url(self):
        return reverse("inscricoes:detalhe_mentora", args=[self.cand.pk])

    def test_aluna_recebe_403(self):
        self.client.force_login(self.c["alunas"][0])
        self.assertEqual(self.client.get(reverse("inscricoes:lista_mentora")).status_code, 403)
        self.assertEqual(self.client.get(self.url()).status_code, 403)

    def test_lista_e_detalhe(self):
        self.client.force_login(self.c["mentora"])
        self.assertContains(self.client.get(reverse("inscricoes:lista_mentora")), "Marina Duarte")
        resposta = self.client.get(self.url())
        self.assertContains(resposta, "A conta só pode ser criada depois")

    def test_avaliar_e_criar_conta_mostra_a_senha_uma_vez(self):
        self.client.force_login(self.c["mentora"])
        resposta = self.client.post(
            self.url(), {"acao": "avaliar", "status": "aprovada", "observacao": "Carta ótima"}, follow=True
        )
        self.assertContains(resposta, "Avaliação salva.")
        self.cand.refresh_from_db()
        self.assertEqual(self.cand.avaliada_por, self.c["mentora"])

        with mock.patch("inscricoes.services.gerar_senha", return_value="lua-rio-4321"):
            resposta = self.client.post(
                self.url(),
                {"acao": "criar_conta", "email": "marina@exemplo.org", "turma": self.c["turma"].pk},
                follow=True,
            )
        self.assertContains(resposta, "lua-rio-4321")
        self.assertContains(resposta, "Conta criada com o e-mail marina@exemplo.org")
        # a senha nao aparece de novo
        self.assertNotContains(self.client.get(self.url()), "lua-rio-4321")

    def test_turma_de_outra_mentora_nao_aparece_no_formulario(self):
        self.client.force_login(self.c["mentora"])
        self.cand.status = Candidatura.Status.APROVADA
        self.cand.save()
        resposta = self.client.get(self.url())
        self.assertContains(resposta, "Turma A")
        self.assertNotContains(resposta, "Turma B")
