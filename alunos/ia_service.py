import json
import logging
from datetime import timedelta

from django.conf import settings
from django.db.models import Count, Sum
from django.utils import timezone

from .models import Aluno, AulaColetiva, CheckIn, Matricula, Pagamento

logger = logging.getLogger(__name__)

# ---------- Instruções e opções ----------

INSTRUCAO = (
    "Você é o assistente do administrador de uma academia. "
    "Responda sempre em português do Brasil, de forma curta e objetiva. "
    "Use SOMENTE os indicadores fornecidos. "
    "Se a pergunta não puder ser respondida com esses indicadores, diga isso "
    "claramente e não invente números. "
    "Nunca peça nem revele dados pessoais de alunos: você só recebe números agregados."
)

OBJETIVOS = ["Emagrecimento", "Hipertrofia (ganho de massa)", "Condicionamento físico", "Saúde e bem-estar"]
NIVEIS = ["Iniciante", "Intermediário", "Avançado"]
DIAS = [2, 3, 4, 5, 6]
DURACOES = [30, 45, 60, 90]

INSTRUCAO_TREINO = (
    "Você é um assistente de uma academia que sugere treinos gerais de musculação e "
    "condicionamento. Responda em português do Brasil, em texto simples, sem formatação "
    "markdown (não use asteriscos nem #). Monte um plano semanal com um bloco para cada "
    "dia de treino (Dia 1, Dia 2...), com 4 a 6 exercícios comuns de academia por dia, "
    "indicando séries e repetições, e inclua uma linha de aquecimento e uma de alongamento. "
    "Respeite o número de dias e a duração informados. Não dê orientação médica nem "
    "nutricional. Em caso de dúvida sobre saúde, recomende procurar um profissional. "
    "Termine sempre com a frase: Sugestão geral: peça a validação de um instrutor antes de começar."
)

MENSAGEM_ERRO = (
    "Não foi possível consultar o assistente agora. Tente novamente em instantes. "
    "As demais telas do sistema continuam funcionando normalmente."
)


# ---------- Indicadores do administrador ----------

def coletar_indicadores():
    """Busca no banco apenas números agregados (nada de nomes ou e-mails)."""
    hoje = timezone.localdate()
    inicio_mes = hoje.replace(day=1)

    pagamentos = {}
    for status in ("PAGO", "PENDENTE", "ATRASADO"):
        agregado = Pagamento.objects.filter(status=status).aggregate(
            quantidade=Count("id"), valor_total=Sum("valor")
        )
        pagamentos[status] = {
            "quantidade": agregado["quantidade"],
            "valor_total": round(float(agregado["valor_total"] or 0), 2),
        }
    pagamentos["pendentes_com_vencimento_passado"] = Pagamento.objects.filter(
        status="PENDENTE", data_vencimento__lt=hoje
    ).count()

    por_plano = (
        Matricula.objects.filter(ativa=True)
        .values("plano__nome")
        .annotate(total=Count("aluno", distinct=True))
    )

    aulas = []
    for aula in AulaColetiva.objects.annotate(inscritos=Count("inscricoes")):
        aulas.append({
            "nome": aula.nome,
            "dia": aula.get_dia_semana_display(),
            "horario": aula.horario.strftime("%H:%M"),
            "vagas": aula.vagas,
            "inscritos": aula.inscritos,
        })

    return {
        "data_de_hoje": hoje.isoformat(),
        "alunos": {
            "total_cadastrados": Aluno.objects.count(),
            "com_matricula_ativa": Matricula.objects.filter(ativa=True)
            .values("aluno").distinct().count(),
            "novos_no_mes_atual": Aluno.objects.filter(data_cadastro__gte=inicio_mes).count(),
        },
        "alunos_com_matricula_ativa_por_plano": {
            item["plano__nome"]: item["total"] for item in por_plano
        },
        "pagamentos": pagamentos,
        "frequencia": {
            "checkins_no_mes_atual": CheckIn.objects.filter(
                data_hora__date__gte=inicio_mes
            ).count(),
            "checkins_ultimos_30_dias": CheckIn.objects.filter(
                data_hora__date__gte=hoje - timedelta(days=30)
            ).count(),
        },
        "aulas_coletivas": aulas,
    }


# ---------- Chamada à IA ----------

def _consultar_ia(prompt, instrucao, temperatura=0.2):
    """Chama a API do Gemini. Se algo falhar, devolve uma mensagem amigável."""
    try:
        from google import genai
        from google.genai import types

        client = genai.Client()  # lê a chave da variável GEMINI_API_KEY
        resposta = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=instrucao,
                temperature=temperatura,
            ),
        )
        return resposta.text or "A IA não retornou resposta. Tente novamente."
    except Exception:
        logger.exception("Falha ao consultar a API do Gemini")
        return MENSAGEM_ERRO


def responder_pergunta(pergunta, dados):
    """Assistente de indicadores do administrador (RF13)."""
    prompt = (
        "Indicadores atuais da academia (JSON):\n"
        f"{json.dumps(dados, ensure_ascii=False, indent=2)}\n\n"
        f"Pergunta do administrador: {pergunta}"
    )
    return _consultar_ia(prompt, INSTRUCAO)


def sugerir_treino(objetivo, nivel, dias, duracao):
    """Sugestão de treino para o aluno (RF16). Recebe só as quatro escolhas, sem dados pessoais."""
    prompt = (
        f"Objetivo: {objetivo}\n"
        f"Nível: {nivel}\n"
        f"Dias de treino por semana: {dias}\n"
        f"Duração de cada treino: {duracao} minutos\n\n"
        "Monte a sugestão de treino."
    )
    return _consultar_ia(prompt, INSTRUCAO_TREINO, temperatura=0.5)