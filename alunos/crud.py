from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import CreateView, DeleteView, UpdateView

from .decorators import admin_required


@method_decorator(admin_required, name="dispatch")
class CrudCreate(CreateView):
    template_name = "alunos/form.html"
    nome = "registro"      # ex.: "plano"
    titulo = "Novo cadastro"
    lista = None           # nome da rota da lista, ex.: "lista_planos"

    def get_success_url(self):
        return reverse_lazy(self.lista)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = self.titulo
        ctx["voltar"] = reverse(self.lista)
        return ctx

    def form_valid(self, form):
        resposta = super().form_valid(form)
        messages.success(self.request, f"Dados de {self.nome} salvos com sucesso.")
        return resposta


@method_decorator(admin_required, name="dispatch")
class CrudUpdate(UpdateView):
    template_name = "alunos/form.html"
    nome = "registro"
    titulo = "Editar cadastro"
    lista = None

    def get_success_url(self):
        return reverse_lazy(self.lista)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["titulo"] = self.titulo
        ctx["voltar"] = reverse(self.lista)
        return ctx

    def form_valid(self, form):
        resposta = super().form_valid(form)
        messages.success(self.request, f"Dados de {self.nome} atualizados com sucesso.")
        return resposta


@method_decorator(admin_required, name="dispatch")
class CrudDelete(DeleteView):
    template_name = "alunos/confirmar_exclusao.html"
    nome = "registro"
    lista = None
    aviso = ""             # alerta extra mostrado antes de excluir

    def get_success_url(self):
        return reverse_lazy(self.lista)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["nome"] = self.nome
        ctx["aviso"] = self.aviso
        ctx["voltar"] = reverse(self.lista)
        return ctx

    def form_valid(self, form):
        try:
            resposta = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                f"Não é possível excluir o registro de {self.nome}, pois ele está em uso em outros registros.",
            )
            return redirect(self.lista)
        messages.success(self.request, f"Registro de {self.nome} excluído com sucesso.")
        return resposta