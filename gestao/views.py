from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from contas.permissions import mentora_requerida

from . import services
from .forms import AjustePontosForm


@mentora_requerida
def inicio(request):
    return render(request, "gestao/inicio.html", {"turmas": services.turmas_da_mentora(request.user)})


@mentora_requerida
def turma(request, pk):
    turma = services.turma_da_mentora(request.user, pk)
    contexto = services.painel_da_turma(turma)
    contexto["form_ajuste"] = AjustePontosForm(initial={"turma": turma.pk}, alunas=contexto["alunas"])
    return render(request, "gestao/turma.html", contexto)


@require_POST
@mentora_requerida
def pontos(request):
    alunas = services.alunas_da_mentora(request.user)
    form = AjustePontosForm(request.POST, alunas=alunas)
    destino = reverse("gestao:inicio")
    if not form.is_valid():
        for erros in form.errors.values():
            for erro in erros:
                messages.error(request, erro)
        turma_id = request.POST.get("turma", "")
        if turma_id.isdigit():
            destino = reverse("gestao:turma", args=[int(turma_id)])
        return redirect(destino)

    dados = form.cleaned_data
    destino = reverse("gestao:turma", args=[dados["turma"]])
    try:
        pontuacao, limitado = services.ajustar_pontos(
            request.user, dados["aluna"], dados["valor"], dados["motivo"]
        )
    except services.AjusteInvalido as erro:
        messages.error(request, str(erro))
        return redirect(destino)

    nome = pontuacao.aluna.primeiro_nome
    if limitado:
        messages.warning(request, f"{nome} ficou com 0 pontos: o total não pode ficar negativo.")
    elif pontuacao.valor > 0:
        messages.success(request, f"{nome} ganhou {pontuacao.valor} pontos.")
    else:
        messages.success(request, f"{nome} perdeu {-pontuacao.valor} pontos.")
    return redirect(destino)
