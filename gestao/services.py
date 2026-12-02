"""regras da gestao: painel da turma (rn08) e ajuste de pontos pela mentora (rn06, rn07)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from trilha.models import Desafio, Pontuacao
from trilha.services import total_pontos

from .managers import alunas_com_progresso
from .models import Turma, TurmaUsuaria

DIAS_PARA_PARADA = 7


class AjusteInvalido(Exception):
    """o ajuste de pontos nao pode ser feito."""


def turmas_da_mentora(mentora):
    return Turma.objects.da_mentora(mentora).ativas().com_contagem()


def turma_da_mentora(mentora, turma_id):
    """rn08: turma de outra mentora da 404, como se nao existisse."""
    return get_object_or_404(Turma.objects.da_mentora(mentora), pk=turma_id)


def alunas_da_mentora(mentora):
    ids = TurmaUsuaria.objects.da_mentora(mentora).values("usuaria")
    return get_user_model().objects.filter(pk__in=ids)


def painel_da_turma(turma, agora=None):
    agora = agora or timezone.now()
    limite = agora - timedelta(days=DIAS_PARA_PARADA)
    alunas = list(alunas_com_progresso(turma))
    for aluna in alunas:
        referencia = aluna.ultimo_avanco or aluna.date_joined
        aluna.parada = referencia < limite
        aluna.dias_parada = (agora - referencia).days
    return {
        "turma": turma,
        "alunas": alunas,
        "total_desafios": Desafio.objects.count(),
        "total_paradas": sum(1 for a in alunas if a.parada),
    }


def ajustar_pontos(mentora, aluna_id, valor, motivo):
    """rn06: a mentora da ou tira pontos, sempre com motivo.
    rn07: o total nunca fica negativo; um ajuste que deixaria negativo e limitado a zerar.

    devolve (pontuacao, limitado).
    """
    motivo = (motivo or "").strip()
    if not motivo:
        raise AjusteInvalido("Escreva o motivo do ajuste.")
    if not valor:
        raise AjusteInvalido("O valor do ajuste não pode ser zero.")

    aluna = get_object_or_404(alunas_da_mentora(mentora), pk=aluna_id)
    with transaction.atomic():
        get_user_model().objects.select_for_update().get(pk=aluna.pk)
        total = total_pontos(aluna)
        limitado = False
        if total + valor < 0:
            valor = -total
            limitado = True
        if valor == 0:
            raise AjusteInvalido(f"{aluna.primeiro_nome} já está com 0 pontos.")
        pontuacao = Pontuacao.objects.create(
            aluna=aluna,
            mentora=mentora,
            valor=valor,
            motivo=motivo,
            origem=Pontuacao.Origem.MENTORA,
        )
    return pontuacao, limitado
