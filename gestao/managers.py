"""consultas da gestao das turmas.

rn08: a mentora so ve e altera turmas as quais esta vinculada. toda view da mentora
parte de turma.objects.da_mentora(mentora), nunca de um filtro no template.
"""
from django.contrib.auth import get_user_model
from django.db import models
from django.db.models import Count, IntegerField, Max, OuterRef, Prefetch, Q, Subquery, Sum
from django.db.models.functions import Coalesce

PAPEL_ALUNA = "aluna"
PAPEL_MENTORA = "mentora"


class TurmaQuerySet(models.QuerySet):
    def da_mentora(self, mentora):
        """turmas em que a mentora esta vinculada como mentora (rn08).

        usa subconsulta (e nao join) para nao atrapalhar as contagens de com_contagem.
        """
        from .models import TurmaUsuaria

        vinculos = TurmaUsuaria.objects.filter(usuaria=mentora, papel=PAPEL_MENTORA)
        return self.filter(pk__in=vinculos.values("turma"))

    def ativas(self):
        return self.filter(arquivada=False)

    def com_contagem(self):
        return self.annotate(
            total_alunas=Count("vinculos", filter=Q(vinculos__papel=PAPEL_ALUNA), distinct=True)
        )

    def com_alunas(self):
        """traz as alunas de cada turma numa consulta so (em turma.vinculos_alunas)."""
        from .models import TurmaUsuaria

        return self.prefetch_related(
            Prefetch(
                "vinculos",
                queryset=TurmaUsuaria.objects.filter(papel=PAPEL_ALUNA)
                .select_related("usuaria")
                .order_by("usuaria__first_name"),
                to_attr="vinculos_alunas",
            )
        )


class TurmaUsuariaQuerySet(models.QuerySet):
    def alunas(self):
        return self.filter(papel=PAPEL_ALUNA).select_related("usuaria", "turma")

    def da_mentora(self, mentora):
        """vinculos de alunas das turmas da mentora (rn08)."""
        from .models import Turma

        return self.alunas().filter(turma__in=Turma.objects.da_mentora(mentora))


def alunas_com_progresso(turma):
    """alunas da turma com desafios feitos, ultimo avanco e pontos, numa unica consulta."""
    from trilha.models import Pontuacao

    pontos = (
        Pontuacao.objects.filter(aluna=OuterRef("pk"))
        .values("aluna")
        .annotate(total=Sum("valor"))
        .values("total")
    )
    return (
        get_user_model()
        .objects.filter(vinculos__turma=turma, vinculos__papel=PAPEL_ALUNA)
        .annotate(
            desafios_feitos=Count(
                "progressos", filter=Q(progressos__desafio__isnull=False), distinct=True
            ),
            simuladores_feitos=Count(
                "progressos", filter=Q(progressos__simulador__isnull=False), distinct=True
            ),
            ultimo_avanco=Max("progressos__concluido_em"),
            pontos=Coalesce(Subquery(pontos, output_field=IntegerField()), 0),
        )
        .order_by("first_name", "email")
    )
