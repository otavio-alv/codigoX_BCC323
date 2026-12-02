from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from contas.permissions import mentora_requerida

from . import services
from .forms import AvaliacaoForm, CandidaturaForm, ConsultaProtocoloForm, CriarContaForm
from .models import Candidatura


def inscricao(request):
    form = CandidaturaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        candidatura = services.registrar_candidatura(form)
        messages.success(
            request,
            f"Inscrição enviada! O seu protocolo é {candidatura.protocolo}. Guarde esse número para consultar.",
        )
        return redirect(f"{reverse('inscricoes:status')}?protocolo={candidatura.protocolo}")
    return render(request, "inscricoes/formulario.html", {"form": form})


def status(request):
    form = ConsultaProtocoloForm(request.GET or None)
    candidatura = None
    procurou = False
    if form.is_bound and form.is_valid():
        procurou = True
        candidatura = services.buscar_por_protocolo(form.cleaned_data["protocolo"])
    return render(
        request,
        "inscricoes/status.html",
        {"form": form, "candidatura": candidatura, "procurou": procurou},
    )


@mentora_requerida
def lista_mentora(request):
    filtros = {
        "status": request.GET.get("status", ""),
        "cidade": request.GET.get("cidade", ""),
        "busca": request.GET.get("busca", ""),
    }
    contexto = {
        "candidaturas": services.listar(**filtros),
        "filtros": filtros,
        "status_opcoes": Candidatura.Status.choices,
        "cidades": services.cidades(),
    }
    return render(request, "inscricoes/mentora/lista.html", contexto)


@mentora_requerida
def detalhe_mentora(request, pk):
    candidatura = get_object_or_404(Candidatura.objects.select_related("avaliada_por", "conta"), pk=pk)
    form_avaliacao = AvaliacaoForm(instance=candidatura)
    form_conta = CriarContaForm(mentora=request.user)

    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao == "avaliar":
            form_avaliacao = AvaliacaoForm(request.POST)
            if form_avaliacao.is_valid():
                try:
                    services.avaliar(
                        request.user,
                        candidatura,
                        form_avaliacao.cleaned_data["status"],
                        form_avaliacao.cleaned_data["observacao"],
                    )
                except services.ContaNaoPermitida as erro:
                    messages.error(request, str(erro))
                else:
                    messages.success(request, "Avaliação salva.")
                return redirect("inscricoes:detalhe_mentora", pk=candidatura.pk)
        elif acao == "criar_conta":
            form_conta = CriarContaForm(request.POST, mentora=request.user)
            if form_conta.is_valid():
                try:
                    aluna, senha = services.criar_conta(
                        request.user,
                        candidatura,
                        form_conta.cleaned_data["email"],
                        form_conta.cleaned_data["turma"],
                    )
                except services.ContaNaoPermitida as erro:
                    messages.error(request, str(erro))
                else:
                    messages.success(
                        request,
                        f"Conta criada! E-mail: {aluna.email} · senha inicial: {senha} . "
                        "Anote e entregue para a aluna: esta senha não aparece de novo.",
                    )
                return redirect("inscricoes:detalhe_mentora", pk=candidatura.pk)

    contexto = {
        "candidatura": candidatura,
        "form_avaliacao": form_avaliacao,
        "form_conta": form_conta,
        "pode_criar_conta": candidatura.status == Candidatura.Status.APROVADA and not candidatura.conta_id,
    }
    return render(request, "inscricoes/mentora/detalhe.html", contexto)
