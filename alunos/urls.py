from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views, views_cadastro as cad
from .forms import NovaSenhaForm, RecuperarSenhaForm

urlpatterns = [
    path("", views.home, name="home"),

    # ---------- administrador: consultas ----------
    path("login-admin/", views.admin_login, name="admin_login"),
    path("alunos/", views.lista_alunos, name="lista_alunos"),
    path("planos/", views.lista_planos, name="lista_planos"),
    path("matriculas/", views.lista_matriculas, name="lista_matriculas"),
    path("pagamentos/", views.lista_pagamentos, name="lista_pagamentos"),
    path("instrutores/", views.lista_instrutores, name="lista_instrutores"),
    path("fichas-treino/", views.lista_fichas, name="lista_fichas"),
    path("checkins/", views.lista_checkins, name="lista_checkins"),
    path("aulas/", views.lista_aulas, name="lista_aulas"),
    path("assistente-ia/", views.assistente_ia, name="assistente_ia"),
    path("dashboard/", views.dashboard, name="dashboard"),

    # ---------- administrador: cadastros ----------
    path("planos/novo/", cad.PlanoNovo.as_view(), name="plano_novo"),
    path("planos/<int:pk>/editar/", cad.PlanoEditar.as_view(), name="plano_editar"),
    path("planos/<int:pk>/excluir/", cad.PlanoExcluir.as_view(), name="plano_excluir"),

    path("alunos/novo/", cad.AlunoNovo.as_view(), name="aluno_novo"),
    path("alunos/<int:pk>/editar/", cad.AlunoEditar.as_view(), name="aluno_editar"),
    path("alunos/<int:pk>/excluir/", cad.AlunoExcluir.as_view(), name="aluno_excluir"),

    path("instrutores/novo/", cad.InstrutorNovo.as_view(), name="instrutor_novo"),
    path("instrutores/<int:pk>/editar/", cad.InstrutorEditar.as_view(), name="instrutor_editar"),
    path("instrutores/<int:pk>/excluir/", cad.InstrutorExcluir.as_view(), name="instrutor_excluir"),
    path("instrutores/<int:pk>/aprovar/", views.aprovar_instrutor, name="aprovar_instrutor"),

    path("matriculas/novo/", cad.MatriculaNova.as_view(), name="matricula_nova"),
    path("matriculas/<int:pk>/editar/", cad.MatriculaEditar.as_view(), name="matricula_editar"),
    path("matriculas/<int:pk>/excluir/", cad.MatriculaExcluir.as_view(), name="matricula_excluir"),

    path("pagamentos/novo/", cad.PagamentoNovo.as_view(), name="pagamento_novo"),
    path("pagamentos/<int:pk>/editar/", cad.PagamentoEditar.as_view(), name="pagamento_editar"),
    path("pagamentos/<int:pk>/excluir/", cad.PagamentoExcluir.as_view(), name="pagamento_excluir"),
    path("pagamentos/<int:pk>/pagar/", views.marcar_pago, name="marcar_pago"),

    path("aulas/novo/", cad.AulaNova.as_view(), name="aula_nova"),
    path("aulas/<int:pk>/editar/", cad.AulaEditar.as_view(), name="aula_editar"),
    path("aulas/<int:pk>/excluir/", cad.AulaExcluir.as_view(), name="aula_excluir"),

    # ---------- aluno ----------
    path("login-aluno/", views.aluno_login, name="aluno_login"),
    path("logout-aluno/", views.aluno_logout, name="aluno_logout"),
    path("cadastro-aluno/", views.cadastro_aluno, name="cadastro_aluno"),
    path("minha-ficha/", views.minha_ficha, name="minha_ficha"),
    path("fazer-checkin/", views.fazer_checkin, name="fazer_checkin"),
    path("aulas-disponiveis/", views.aulas_disponiveis, name="aulas_disponiveis"),
    path("inscrever-aula/<int:aula_id>/", views.inscrever_aula, name="inscrever_aula"),
    path("meu-pagamento/", views.meu_pagamento, name="meu_pagamento"),
    path("treino-ia/", views.treino_ia, name="treino_ia"),

    # ---------- instrutor ----------
    path("login-instrutor/", views.instrutor_login, name="instrutor_login"),
    path("logout-instrutor/", views.instrutor_logout, name="instrutor_logout"),
    path("cadastro-instrutor/", views.cadastro_instrutor, name="cadastro_instrutor"),
    path("minhas-aulas/", views.minhas_aulas, name="minhas_aulas"),
    path("criar-ficha/", views.criar_ficha, name="criar_ficha"),
    path("editar-ficha/<int:ficha_id>/", views.editar_ficha, name="editar_ficha"),

    # ---------- recuperação de senha (todos os perfis) ----------
    path("recuperar-senha/", auth_views.PasswordResetView.as_view(
        template_name="alunos/recuperar_senha.html",
        email_template_name="alunos/email_redefinir_senha.txt",
        subject_template_name="alunos/email_redefinir_assunto.txt",
        form_class=RecuperarSenhaForm,
        success_url=reverse_lazy("password_reset_done"),
    ), name="password_reset"),
    path("recuperar-senha/enviado/", auth_views.PasswordResetDoneView.as_view(
        template_name="alunos/recuperar_senha_enviado.html",
    ), name="password_reset_done"),
    path("redefinir-senha/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="alunos/redefinir_senha.html",
        form_class=NovaSenhaForm,
        success_url=reverse_lazy("password_reset_complete"),
    ), name="password_reset_confirm"),
    path("redefinir-senha/concluido/", auth_views.PasswordResetCompleteView.as_view(
        template_name="alunos/redefinir_senha_concluido.html",
    ), name="password_reset_complete"),
]