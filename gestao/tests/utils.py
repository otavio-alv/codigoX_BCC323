"""dados de apoio: duas turmas, cada uma com a sua mentora (rn08)."""
from contas.models import Usuaria
from gestao.models import Turma, TurmaUsuaria


def criar_cenario():
    mentora = Usuaria.objects.create_user(
        "mentora@exemplo.org", "x", first_name="Carla", perfil=Usuaria.Perfil.MENTORA
    )
    outra_mentora = Usuaria.objects.create_user(
        "outra@exemplo.org", "x", first_name="Renata", perfil=Usuaria.Perfil.MENTORA
    )
    turma = Turma.objects.create(nome="Turma A", ano=2026)
    outra_turma = Turma.objects.create(nome="Turma B", ano=2026)
    alunas = [
        Usuaria.objects.create_user(f"aluna{i}@exemplo.org", "x", first_name=nome)
        for i, nome in enumerate(["Alice", "Bianca", "Clara"], start=1)
    ]
    aluna_de_fora = Usuaria.objects.create_user("fora@exemplo.org", "x", first_name="Gabi")
    TurmaUsuaria.objects.create(turma=turma, usuaria=mentora, papel="mentora")
    TurmaUsuaria.objects.create(turma=outra_turma, usuaria=outra_mentora, papel="mentora")
    for aluna in alunas:
        TurmaUsuaria.objects.create(turma=turma, usuaria=aluna, papel="aluna")
    TurmaUsuaria.objects.create(turma=outra_turma, usuaria=aluna_de_fora, papel="aluna")
    return {
        "mentora": mentora,
        "outra_mentora": outra_mentora,
        "turma": turma,
        "outra_turma": outra_turma,
        "alunas": alunas,
        "aluna_de_fora": aluna_de_fora,
    }
