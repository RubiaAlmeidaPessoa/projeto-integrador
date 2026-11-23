from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import ExtractWeekDay, TruncDate
from django.utils import timezone

from .models import Aluno, AulaColetiva, CheckIn, Matricula, Pagamento

DIAS_SEMANA = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]


def _dinheiro(valor):
    return round(float(valor or 0), 2)


def montar_dashboard():
    """Calcula todos os números e dados de gráficos da tela de indicadores."""
    hoje = timezone.localdate()
    inicio_mes = hoje.replace(day=1)
    inicio_proximo_mes = (inicio_mes + timedelta(days=32)).replace(day=1)

    # ---------- alunos e matrículas ----------
    matriculas_ativas = Matricula.objects.filter(ativa=True)
    alunos_ativos = matriculas_ativas.values("aluno").distinct().count()
    total_alunos = Aluno.objects.count()
    novos_mes = Aluno.objects.filter(data_cadastro__gte=inicio_mes).count()
    vencendo_7dias = matriculas_ativas.filter(
        data_vencimento__range=(hoje, hoje + timedelta(days=7))
    ).count()
    vencidas_ativas = matriculas_ativas.filter(data_vencimento__lt=hoje).count()

    # ---------- pagamentos ----------
    em_atraso = Pagamento.objects.filter(
        Q(status="ATRASADO") | Q(status="PENDENTE", data_vencimento__lt=hoje)
    ).aggregate(qtd=Count("id"), valor=Sum("valor"))
    ja_venceram = Pagamento.objects.filter(data_vencimento__lte=hoje).count()
    taxa_inadimplencia = round(em_atraso["qtd"] * 100 / ja_venceram, 1) if ja_venceram else 0
    a_receber = Pagamento.objects.exclude(status="PAGO").aggregate(v=Sum("valor"))["v"]
    recebido_mes = Pagamento.objects.filter(
        status="PAGO",
        data_vencimento__gte=inicio_mes,
        data_vencimento__lt=inicio_proximo_mes,
    ).aggregate(v=Sum("valor"))["v"]
    por_status = {
        status: Pagamento.objects.filter(status=status).count()
        for status in ("PAGO", "PENDENTE", "ATRASADO")
    }

    # ---------- frequência ----------
    checkins_mes = CheckIn.objects.filter(data_hora__date__gte=inicio_mes).count()
    media_dia = round(checkins_mes / hoje.day, 1)

    inicio_serie = hoje - timedelta(days=13)
    por_dia = dict(
        CheckIn.objects.filter(data_hora__date__gte=inicio_serie)
        .annotate(dia=TruncDate("data_hora"))
        .values("dia")
        .annotate(total=Count("id"))
        .order_by()
        .values_list("dia", "total")
    )
    dias_serie = [inicio_serie + timedelta(days=i) for i in range(14)]

    por_semana = dict(
        CheckIn.objects.filter(data_hora__date__gte=hoje - timedelta(days=30))
        .annotate(dia_semana=ExtractWeekDay("data_hora"))  # 1 = domingo ... 7 = sábado
        .values("dia_semana")
        .annotate(total=Count("id"))
        .order_by()
        .values_list("dia_semana", "total")
    )

    # ---------- alunos por plano ----------
    por_plano = list(
        matriculas_ativas.values("plano__nome")
        .annotate(total=Count("aluno", distinct=True))
        .order_by("-total")
    )

    # ---------- ocupação das aulas ----------
    aulas = []
    for aula in AulaColetiva.objects.annotate(inscritos=Count("inscricoes")):
        ocupacao = min(100, round(aula.inscritos * 100 / aula.vagas)) if aula.vagas else 0
        aulas.append({
            "rotulo": f"{aula.nome} ({aula.get_dia_semana_display()[:3]} {aula.horario:%H:%M})",
            "inscritos": aula.inscritos,
            "vagas": aula.vagas,
            "ocupacao": ocupacao,
        })
    aulas.sort(key=lambda a: a["ocupacao"], reverse=True)

    return {
        "hoje": hoje,
        "alunos_ativos": alunos_ativos,
        "total_alunos": total_alunos,
        "novos_mes": novos_mes,
        "vencendo_7dias": vencendo_7dias,
        "vencidas_ativas": vencidas_ativas,
        "inadimplencia": {
            "taxa": taxa_inadimplencia,
            "qtd": em_atraso["qtd"],
            "valor": _dinheiro(em_atraso["valor"]),
        },
        "a_receber": _dinheiro(a_receber),
        "recebido_mes": _dinheiro(recebido_mes),
        "checkins_mes": checkins_mes,
        "media_dia": media_dia,
        "aulas": aulas,
        "graficos": {
            "checkins14": {
                "labels": [d.strftime("%d/%m") for d in dias_serie],
                "valores": [por_dia.get(d, 0) for d in dias_serie],
            },
            "planos": {
                "labels": [item["plano__nome"] for item in por_plano],
                "valores": [item["total"] for item in por_plano],
            },
            "pagamentos": {
                "labels": ["Pago", "Pendente", "Atrasado"],
                "valores": [por_status["PAGO"], por_status["PENDENTE"], por_status["ATRASADO"]],
            },
            "semana": {
                "labels": DIAS_SEMANA,
                "valores": [por_semana.get(n, 0) for n in range(1, 8)],
            },
        },
    }