from .crud import CrudCreate, CrudDelete, CrudUpdate
from .forms import (
    AlunoForm, AulaForm, InstrutorForm, MatriculaForm, PagamentoForm, PlanoForm,
)
from .models import Aluno, AulaColetiva, Instrutor, Matricula, Pagamento, Plano


# ---------- PLANOS ----------

class PlanoNovo(CrudCreate):
    model = Plano
    form_class = PlanoForm
    nome = "plano"
    titulo = "Novo plano"
    lista = "lista_planos"


class PlanoEditar(CrudUpdate):
    model = Plano
    form_class = PlanoForm
    nome = "plano"
    titulo = "Editar plano"
    lista = "lista_planos"


class PlanoExcluir(CrudDelete):
    model = Plano
    nome = "plano"
    lista = "lista_planos"


# ---------- ALUNOS ----------

class AlunoNovo(CrudCreate):
    model = Aluno
    form_class = AlunoForm
    nome = "aluno"
    titulo = "Novo aluno"
    lista = "lista_alunos"


class AlunoEditar(CrudUpdate):
    model = Aluno
    form_class = AlunoForm
    nome = "aluno"
    titulo = "Editar aluno"
    lista = "lista_alunos"


class AlunoExcluir(CrudDelete):
    model = Aluno
    nome = "aluno"
    lista = "lista_alunos"
    aviso = (
        "Ao excluir o aluno, também serão excluídos o login de acesso, as matrículas, "
        "os pagamentos, os check-ins, as fichas de treino e as inscrições em aulas dele."
    )

    def form_valid(self, form):
        usuario = self.object.usuario
        aluno_pk = self.object.pk
        resposta = super().form_valid(form)
        # só apaga o login se o aluno foi realmente excluído (e nunca um administrador)
        if usuario and not usuario.is_staff and not Aluno.objects.filter(pk=aluno_pk).exists():
            usuario.delete()
        return resposta


# ---------- INSTRUTORES ----------

class InstrutorNovo(CrudCreate):
    model = Instrutor
    form_class = InstrutorForm
    nome = "instrutor"
    titulo = "Novo instrutor"
    lista = "lista_instrutores"


class InstrutorEditar(CrudUpdate):
    model = Instrutor
    form_class = InstrutorForm
    nome = "instrutor"
    titulo = "Editar instrutor"
    lista = "lista_instrutores"


class InstrutorExcluir(CrudDelete):
    model = Instrutor
    nome = "instrutor"
    lista = "lista_instrutores"
    aviso = (
        "O login de acesso do instrutor será excluído. As aulas e as fichas de treino dele "
        "continuam cadastradas, mas ficam sem instrutor definido."
    )

    def form_valid(self, form):
        usuario = self.object.usuario
        instrutor_pk = self.object.pk
        resposta = super().form_valid(form)
        if usuario and not usuario.is_staff and not Instrutor.objects.filter(pk=instrutor_pk).exists():
            usuario.delete()
        return resposta


# ---------- MATRÍCULAS ----------

class MatriculaNova(CrudCreate):
    model = Matricula
    form_class = MatriculaForm
    nome = "matrícula"
    titulo = "Nova matrícula"
    lista = "lista_matriculas"


class MatriculaEditar(CrudUpdate):
    model = Matricula
    form_class = MatriculaForm
    nome = "matrícula"
    titulo = "Editar matrícula"
    lista = "lista_matriculas"


class MatriculaExcluir(CrudDelete):
    model = Matricula
    nome = "matrícula"
    lista = "lista_matriculas"
    aviso = "Os pagamentos ligados a esta matrícula também serão excluídos."


# ---------- PAGAMENTOS ----------

class PagamentoNovo(CrudCreate):
    model = Pagamento
    form_class = PagamentoForm
    nome = "pagamento"
    titulo = "Novo pagamento"
    lista = "lista_pagamentos"


class PagamentoEditar(CrudUpdate):
    model = Pagamento
    form_class = PagamentoForm
    nome = "pagamento"
    titulo = "Editar pagamento"
    lista = "lista_pagamentos"


class PagamentoExcluir(CrudDelete):
    model = Pagamento
    nome = "pagamento"
    lista = "lista_pagamentos"


# ---------- AULAS ----------

class AulaNova(CrudCreate):
    model = AulaColetiva
    form_class = AulaForm
    nome = "aula"
    titulo = "Nova aula coletiva"
    lista = "lista_aulas"


class AulaEditar(CrudUpdate):
    model = AulaColetiva
    form_class = AulaForm
    nome = "aula"
    titulo = "Editar aula coletiva"
    lista = "lista_aulas"


class AulaExcluir(CrudDelete):
    model = AulaColetiva
    nome = "aula"
    lista = "lista_aulas"
    aviso = "As inscrições dos alunos nesta aula também serão excluídas."