"""regras de negocio das inscricoes: consentimento (rn10), avaliacao e criacao de conta (rn09)."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q

from contas.services import gerar_senha
from gestao.models import Turma, TurmaUsuaria

from .models import Candidatura

IDADE_ADULTA = 18


def validar_consentimento(idade, nome_responsavel, contato_responsavel, consentimento):
    """rn10: candidata menor de idade precisa dos dados e do consentimento da pessoa responsavel.

    devolve um dicionario campo -> mensagem; vazio quando esta tudo certo.
    """
    erros = {}
    if idade is None or idade >= IDADE_ADULTA:
        return erros
    if not (nome_responsavel or "").strip():
        erros["nome_responsavel"] = "Como você tem menos de 18 anos, precisamos do nome da pessoa responsável."
    if not (contato_responsavel or "").strip():
        erros["contato_responsavel"] = "Coloque um telefone ou e-mail da pessoa responsável."
    if not consentimento:
        erros["consentimento"] = "A pessoa responsável precisa autorizar a sua inscrição."
    return erros


def registrar_candidatura(form):
    """salva a candidatura de um formulario ja validado."""
    return form.save()


def buscar_por_protocolo(protocolo):
    protocolo = (protocolo or "").strip().upper()
    if not protocolo:
        return None
    return Candidatura.objects.filter(protocolo=protocolo).first()


class ContaNaoPermitida(Exception):
    """a conta da aluna nao pode ser criada a partir desta candidatura."""


def listar(status="", cidade="", busca=""):
    candidaturas = Candidatura.objects.select_related("avaliada_por", "conta")
    if status:
        candidaturas = candidaturas.filter(status=status)
    if cidade:
        candidaturas = candidaturas.filter(cidade__icontains=cidade.strip())
    if busca:
        busca = busca.strip()
        candidaturas = candidaturas.filter(Q(nome__icontains=busca) | Q(protocolo__iexact=busca))
    return candidaturas


def cidades():
    return Candidatura.objects.order_by("cidade").values_list("cidade", flat=True).distinct()


def avaliar(mentora, candidatura, status, observacao):
    with transaction.atomic():
        # le de novo do banco: a conta pode ter sido criada por outra aba
        atual = Candidatura.objects.select_for_update().get(pk=candidatura.pk)
        if atual.conta_id and status != Candidatura.Status.APROVADA:
            raise ContaNaoPermitida(
                "Esta candidata já tem conta; a candidatura não pode deixar de ser aprovada."
            )
        atual.status = status
        atual.observacao = observacao
        atual.avaliada_por = mentora
        atual.save(update_fields=["status", "observacao", "avaliada_por"])
    return atual


def criar_conta(mentora, candidatura, email, turma):
    """rn09: so candidatura aprovada gera conta de aluna.

    a senha inicial e gerada aqui, devolvida uma unica vez e nao fica guardada em lugar nenhum.
    devolve (aluna, senha).
    """
    Usuaria = get_user_model()
    email = (email or "").strip().lower()
    with transaction.atomic():
        # trava a candidatura: dois cliques em "criar conta" nao geram duas contas
        atual = Candidatura.objects.select_for_update().get(pk=candidatura.pk)
        if atual.status != Candidatura.Status.APROVADA:
            raise ContaNaoPermitida("Só candidatura aprovada pode virar conta de aluna.")
        if atual.conta_id:
            raise ContaNaoPermitida("Esta candidata já tem conta.")
        if not Turma.objects.da_mentora(mentora).filter(pk=turma.pk).exists():
            raise ContaNaoPermitida("Escolha uma das suas turmas.")
        if Usuaria.objects.filter(email__iexact=email).exists():
            raise ContaNaoPermitida("Já existe uma conta com este e-mail.")

        nome, _, sobrenome = atual.nome.strip().partition(" ")
        senha = gerar_senha()
        aluna = Usuaria.objects.create_user(
            email,
            senha,
            first_name=nome[:150],
            last_name=sobrenome[:150],
            perfil=Usuaria.Perfil.ALUNA,
        )
        TurmaUsuaria.objects.create(turma=turma, usuaria=aluna, papel=TurmaUsuaria.Papel.ALUNA)
        atual.conta = aluna
        atual.save(update_fields=["conta"])
    candidatura.conta = aluna
    return aluna, senha
