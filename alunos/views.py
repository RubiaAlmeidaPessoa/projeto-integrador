import json
import time

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from .dashboard import montar_dashboard

from .decorators import admin_required, aluno_required, instrutor_required
from .forms import CadastroAlunoForm, CadastroInstrutorForm
from .ia_service import (
    DIAS, DURACOES, NIVEIS, OBJETIVOS,
    coletar_indicadores, responder_pergunta, sugerir_treino,
)
from .models import (
    Aluno, AulaColetiva, CheckIn, ExercicioFicha, FichaTreino, Inscricao,
    Instrutor, Matricula, Pagamento, Plano,
)


def home(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("dashboard")
        if hasattr(request.user, "aluno"):
            return redirect("minha_ficha")
        if hasattr(request.user, "instrutor"):
            return redirect("minhas_aulas")
    return render(request, "alunos/home.html")


# ---------- ADMINISTRADOR ----------

def admin_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard")
    if request.method == "POST":
        usuario = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if usuario is not None and usuario.is_staff:
            login(request, usuario)
            return redirect("dashboard")
        erro = (
            "Usuário ou senha inválidos."
            if usuario is None
            else "Este acesso é exclusivo para administradores."
        )
        return render(request, "alunos/admin_login.html", {"erro": erro})
    return render(request, "alunos/admin_login.html")


@admin_required
def lista_alunos(request):
    alunos = Aluno.objects.all()
    return render(request, "alunos/lista_alunos.html", {"alunos": alunos})


@admin_required
def lista_planos(request):
    planos = Plano.objects.all()
    return render(request, "alunos/lista_planos.html", {"planos": planos})


@admin_required
def lista_matriculas(request):
    matriculas = Matricula.objects.select_related("aluno", "plano").order_by("-data_inicio")
    return render(request, "alunos/lista_matriculas.html", {"matriculas": matriculas})


@admin_required
def lista_pagamentos(request):
    pagamentos = Pagamento.objects.select_related("matricula__aluno").all()
    return render(request, "alunos/lista_pagamentos.html", {"pagamentos": pagamentos})


@admin_required
@require_POST
def marcar_pago(request, pk):
    pagamento = get_object_or_404(Pagamento, pk=pk)
    pagamento.status = "PAGO"
    pagamento.save()
    messages.success(request, "Pagamento marcado como pago.")
    return redirect("lista_pagamentos")


@admin_required
def lista_instrutores(request):
    instrutores = Instrutor.objects.all()
    return render(request, "alunos/lista_instrutores.html", {"instrutores": instrutores})


@admin_required
@require_POST
def aprovar_instrutor(request, pk):
    instrutor = get_object_or_404(Instrutor, pk=pk)
    instrutor.aprovado = True
    instrutor.save()
    messages.success(request, f"Acesso de {instrutor.nome} aprovado.")
    return redirect("lista_instrutores")


@admin_required
def lista_fichas(request):
    fichas = FichaTreino.objects.select_related("aluno", "instrutor").prefetch_related("exercicios").all()
    return render(request, "alunos/lista_fichas.html", {"fichas": fichas})


@admin_required
def lista_checkins(request):
    checkins = CheckIn.objects.select_related("aluno").order_by("-data_hora")[:50]
    return render(request, "alunos/lista_checkins.html", {"checkins": checkins})


@admin_required
def lista_aulas(request):
    aulas = AulaColetiva.objects.select_related("instrutor").prefetch_related("inscricoes__aluno").all()
    return render(request, "alunos/lista_aulas.html", {"aulas": aulas})

@admin_required
def dashboard(request):
    dados = montar_dashboard()
    return render(request, "alunos/dashboard.html", {"d": dados, "graficos": dados["graficos"]})

# ---------- ALUNO ----------

def aluno_login(request):
    if request.method == "POST":
        usuario = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if usuario is not None:
            login(request, usuario)
            return redirect("minha_ficha")
        return render(request, "alunos/aluno_login.html", {"erro": "Usuário ou senha inválidos."})
    return render(request, "alunos/aluno_login.html")


def aluno_logout(request):
    """Serve para todos os perfis: cada um volta para o seu próprio login."""
    destino = "aluno_login"
    if request.user.is_authenticated:
        if request.user.is_staff:
            destino = "admin_login"
        elif hasattr(request.user, "instrutor"):
            destino = "instrutor_login"
    logout(request)
    return redirect(destino)


@aluno_required
def minha_ficha(request):
    fichas = request.user.aluno.fichas.all()
    return render(request, "alunos/minha_ficha.html", {"fichas": fichas})


@aluno_required
@require_POST
def fazer_checkin(request):
    CheckIn.objects.create(aluno=request.user.aluno)
    return redirect("minha_ficha")


@aluno_required
def aulas_disponiveis(request):
    aulas = AulaColetiva.objects.select_related("instrutor").prefetch_related("inscricoes").all()
    minhas_inscricoes = set(
        Inscricao.objects.filter(aluno=request.user.aluno).values_list("aula_id", flat=True)
    )
    return render(request, "alunos/aulas_disponiveis.html", {
        "aulas": aulas,
        "minhas_inscricoes": minhas_inscricoes,
    })


@aluno_required
@require_POST
def inscrever_aula(request, aula_id):
    aula = get_object_or_404(AulaColetiva, id=aula_id)
    if aula.inscricoes.count() < aula.vagas:
        Inscricao.objects.get_or_create(aula=aula, aluno=request.user.aluno)
    return redirect("aulas_disponiveis")


@aluno_required
def meu_pagamento(request):
    pagamentos = Pagamento.objects.filter(
        matricula__aluno=request.user.aluno
    ).order_by("-data_vencimento")
    return render(request, "alunos/meu_pagamento.html", {"pagamentos": pagamentos})


# ---------- INSTRUTOR ----------

def instrutor_login(request):
    if request.method == "POST":
        usuario = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if usuario is not None:
            login(request, usuario)
            return redirect("minhas_aulas")
        return render(request, "alunos/instrutor_login.html", {"erro": "Usuário ou senha inválidos."})
    return render(request, "alunos/instrutor_login.html")


def instrutor_logout(request):
    logout(request)
    return redirect("instrutor_login")


@instrutor_required
def minhas_aulas(request):
    aulas = AulaColetiva.objects.filter(instrutor=request.user.instrutor)
    return render(request, "alunos/minhas_aulas.html", {"aulas": aulas})


@instrutor_required
def criar_ficha(request):
    alunos = Aluno.objects.all()
    if request.method == "POST":
        ficha = FichaTreino.objects.create(
            aluno_id=request.POST.get("aluno"),
            objetivo=request.POST.get("objetivo"),
            instrutor=request.user.instrutor,
        )
        return redirect("editar_ficha", ficha_id=ficha.id)
    return render(request, "alunos/criar_ficha.html", {"alunos": alunos})


@instrutor_required
def editar_ficha(request, ficha_id):
    ficha = get_object_or_404(FichaTreino, id=ficha_id)
    if request.method == "POST":
        nome = request.POST.get("nome")
        if nome:
            ExercicioFicha.objects.create(
                ficha=ficha,
                nome=nome,
                series=request.POST.get("series") or 3,
                repeticoes=request.POST.get("repeticoes") or 12,
            )
        return redirect("editar_ficha", ficha_id=ficha.id)
    return render(request, "alunos/editar_ficha.html", {"ficha": ficha})


# ---------- ASSISTENTE DE IA (ADMINISTRADOR) ----------

@admin_required
def assistente_ia(request):
    dados = coletar_indicadores()
    pergunta = ""
    resposta = None
    if request.method == "POST":
        pergunta = request.POST.get("pergunta", "").strip()[:300]
        if pergunta:
            resposta = responder_pergunta(pergunta, dados)
    return render(request, "alunos/assistente_ia.html", {
        "pergunta": pergunta,
        "resposta": resposta,
        "dados_json": json.dumps(dados, ensure_ascii=False, indent=2),
    })


# ---------- ASSISTENTE DE IA (ALUNO) ----------

@aluno_required
def treino_ia(request):
    sugestao = None
    erro = None
    escolha = {}
    if request.method == "POST":
        objetivo = request.POST.get("objetivo")
        nivel = request.POST.get("nivel")
        dias = request.POST.get("dias")
        duracao = request.POST.get("duracao")
        escolha = {"objetivo": objetivo, "nivel": nivel, "dias": dias, "duracao": duracao}

        # só aceita exatamente as opções oferecidas nas listas
        valido = (
            objetivo in OBJETIVOS
            and nivel in NIVEIS
            and dias in [str(d) for d in DIAS]
            and duracao in [str(d) for d in DURACOES]
        )
        agora = time.time()
        ultimo = request.session.get("ia_treino_ultimo", 0)

        if not valido:
            erro = "Escolha uma opção válida em cada campo."
        elif agora - ultimo < 30:
            erro = f"Aguarde {int(30 - (agora - ultimo)) + 1} segundos antes de pedir outra sugestão."
        else:
            request.session["ia_treino_ultimo"] = agora
            sugestao = sugerir_treino(objetivo, nivel, int(dias), int(duracao))

    return render(request, "alunos/treino_ia.html", {
        "objetivos": OBJETIVOS,
        "niveis": NIVEIS,
        "dias_opcoes": DIAS,
        "duracoes": DURACOES,
        "sugestao": sugestao,
        "erro": erro,
        "escolha": escolha,
    })


# ---------- AUTOCADASTRO ----------

def cadastro_aluno(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = CadastroAlunoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cadastro realizado! Entre com seu usuário e senha.")
        return redirect("aluno_login")
    return render(request, "alunos/cadastro.html", {
        "form": form,
        "titulo": "Cadastro de aluno",
        "voltar": reverse("aluno_login"),
        "aviso": "",
    })


def cadastro_instrutor(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = CadastroInstrutorForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Cadastro enviado! Você poderá usar o sistema assim que o administrador aprovar o seu acesso.",
        )
        return redirect("instrutor_login")
    return render(request, "alunos/cadastro.html", {
        "form": form,
        "titulo": "Cadastro de instrutor",
        "voltar": reverse("instrutor_login"),
        "aviso": "O seu acesso será liberado depois da aprovação do administrador.",
    })