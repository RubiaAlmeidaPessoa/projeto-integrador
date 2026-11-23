import calendar
from datetime import date

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm

from .models import Aluno, AulaColetiva, Instrutor, Matricula, Pagamento, Plano


def somar_meses(data, meses):
    """Soma meses a uma data (ex.: 31/01 + 1 mês = 28/02 ou 29/02)."""
    indice = data.month - 1 + meses
    ano = data.year + indice // 12
    mes = indice % 12 + 1
    dia = min(data.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia)


class BootstrapFormMixin:
    """Aplica o visual do Bootstrap em todos os campos do formulário."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            if isinstance(campo.widget, forms.CheckboxInput):
                campo.widget.attrs["class"] = "form-check-input"
            elif isinstance(campo.widget, forms.Select):
                campo.widget.attrs["class"] = "form-select"
            else:
                campo.widget.attrs["class"] = "form-control"


# ============================================================ PLANOS

class PlanoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Plano
        fields = ["nome", "valor", "duracao_meses"]
        labels = {
            "nome": "Nome do plano",
            "valor": "Valor (R$)",
            "duracao_meses": "Duração (meses)",
        }

    def clean_valor(self):
        valor = self.cleaned_data["valor"]
        if valor <= 0:
            raise forms.ValidationError("O valor deve ser maior que zero.")
        return valor

    def clean_duracao_meses(self):
        duracao = self.cleaned_data["duracao_meses"]
        if duracao < 1:
            raise forms.ValidationError("A duração deve ser de pelo menos 1 mês.")
        return duracao


# ============================================================ ALUNOS E INSTRUTORES (com login)

class ContaUsuarioForm(BootstrapFormMixin, forms.ModelForm):
    """Base para Aluno e Instrutor: dados do perfil + login (usuário e senha) criados juntos."""

    username = forms.CharField(
        label="Usuário de acesso (login)",
        max_length=150,
        required=False,
        validators=[UnicodeUsernameValidator()],
        help_text="Letras, números e os símbolos @ . + - _ (sem espaços).",
    )
    password = forms.CharField(
        label="Senha",
        required=False,
        widget=forms.PasswordInput(),
        help_text="No cadastro é obrigatória. Na edição, deixe em branco para manter a senha atual.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.usuario_id:
            self.fields["username"].initial = self.instance.usuario.username

    def clean(self):
        dados = super().clean()
        username = (dados.get("username") or "").strip()
        senha = dados.get("password")
        tem_usuario = bool(self.instance.pk and self.instance.usuario_id)
        novo = self.instance.pk is None

        if novo:
            if not username:
                self.add_error("username", "Informe o usuário de acesso.")
            if not senha:
                self.add_error("password", "Informe uma senha.")
        elif tem_usuario:
            if not username:
                self.add_error("username", "O usuário de acesso não pode ficar vazio.")
        else:
            # cadastro antigo, sem login: o acesso é opcional, mas precisa estar completo
            if username and not senha:
                self.add_error("password", "Informe uma senha para criar o acesso.")
            if senha and not username:
                self.add_error("username", "Informe o usuário para criar o acesso.")

        if username:
            existentes = User.objects.filter(username__iexact=username)
            if tem_usuario:
                existentes = existentes.exclude(pk=self.instance.usuario_id)
            if existentes.exists():
                self.add_error("username", "Já existe um usuário com este nome.")

        if senha:
            try:
                validate_password(senha, user=self.instance.usuario if tem_usuario else None)
            except ValidationError as erro:
                self.add_error("password", erro)

        return dados

    @transaction.atomic
    def save(self, commit=True):
        perfil = super().save(commit=False)
        username = (self.cleaned_data.get("username") or "").strip()
        senha = self.cleaned_data.get("password")

        if username:
            usuario = perfil.usuario if perfil.usuario_id else User()
            usuario.username = username
            usuario.email = perfil.email
            usuario.first_name = perfil.nome.split()[0]
            if senha:
                usuario.set_password(senha)  # guarda a senha com hash
            usuario.save()
            perfil.usuario = usuario

        if commit:
            perfil.save()
        return perfil


class AlunoForm(ContaUsuarioForm):
    class Meta:
        model = Aluno
        fields = ["nome", "email"]
        labels = {"nome": "Nome completo", "email": "E-mail"}


class InstrutorForm(ContaUsuarioForm):
    field_order = ["nome", "email", "especialidade", "username", "password", "aprovado"]

    class Meta:
        model = Instrutor
        fields = ["nome", "email", "especialidade", "aprovado"]
        labels = {
            "nome": "Nome completo",
            "email": "E-mail",
            "especialidade": "Especialidade",
            "aprovado": "Acesso aprovado (pode usar as telas de instrutor)",
        }


# ============================================================ MATRÍCULAS

class MatriculaForm(BootstrapFormMixin, forms.ModelForm):
    gerar_pagamento = forms.BooleanField(
        required=False,
        initial=True,
        label="Gerar o primeiro pagamento (pendente) com o valor do plano",
    )

    class Meta:
        model = Matricula
        fields = ["aluno", "plano", "data_inicio", "data_vencimento", "ativa"]
        labels = {
            "aluno": "Aluno",
            "plano": "Plano",
            "data_inicio": "Data de início",
            "data_vencimento": "Data de vencimento",
            "ativa": "Matrícula ativa",
        }
        help_texts = {
            "data_vencimento": "Deixe em branco para calcular pela duração do plano.",
        }
        widgets = {
            "data_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "data_vencimento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["aluno"].queryset = Aluno.objects.order_by("nome")
        self.fields["data_vencimento"].required = False
        if self.instance.pk:
            del self.fields["gerar_pagamento"]  # só faz sentido no cadastro
        else:
            self.fields["data_inicio"].initial = timezone.localdate()

    def clean(self):
        dados = super().clean()
        aluno = dados.get("aluno")
        plano = dados.get("plano")
        inicio = dados.get("data_inicio")
        vencimento = dados.get("data_vencimento")

        if inicio and plano and not vencimento:
            vencimento = somar_meses(inicio, plano.duracao_meses)
            dados["data_vencimento"] = vencimento

        if inicio and vencimento and vencimento < inicio:
            self.add_error("data_vencimento", "O vencimento não pode ser anterior ao início.")

        if aluno and dados.get("ativa"):
            outras = Matricula.objects.filter(aluno=aluno, ativa=True).exclude(pk=self.instance.pk)
            if outras.exists():
                self.add_error(
                    "ativa",
                    "Este aluno já tem uma matrícula ativa. Encerre a anterior "
                    "(desmarque Matrícula ativa) antes de criar outra.",
                )
        return dados

    @transaction.atomic
    def save(self, commit=True):
        criando = self.instance.pk is None
        matricula = super().save(commit=commit)
        if commit and criando and self.cleaned_data.get("gerar_pagamento"):
            Pagamento.objects.create(
                matricula=matricula,
                valor=matricula.plano.valor,
                data_vencimento=matricula.data_inicio,
                status="PENDENTE",
            )
        return matricula


# ============================================================ PAGAMENTOS

class PagamentoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Pagamento
        fields = ["matricula", "valor", "data_vencimento", "status"]
        labels = {
            "matricula": "Matrícula (aluno - plano)",
            "valor": "Valor (R$)",
            "data_vencimento": "Data de vencimento",
            "status": "Status",
        }
        widgets = {
            "data_vencimento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["matricula"].queryset = (
            Matricula.objects.select_related("aluno", "plano").order_by("aluno__nome")
        )

    def clean_valor(self):
        valor = self.cleaned_data["valor"]
        if valor <= 0:
            raise forms.ValidationError("O valor deve ser maior que zero.")
        return valor


# ============================================================ AULAS

class AulaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = AulaColetiva
        fields = ["nome", "instrutor", "dia_semana", "horario", "vagas"]
        labels = {
            "nome": "Nome da aula",
            "instrutor": "Instrutor",
            "dia_semana": "Dia da semana",
            "horario": "Horário",
            "vagas": "Número de vagas",
        }
        widgets = {
            "horario": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # só instrutores aprovados (mais o instrutor atual da aula, ao editar)
        self.fields["instrutor"].queryset = Instrutor.objects.filter(
            Q(aprovado=True) | Q(pk=self.instance.instrutor_id)
        ).order_by("nome")

    def clean_vagas(self):
        vagas = self.cleaned_data["vagas"]
        if vagas < 1:
            raise ValidationError("O número de vagas deve ser de pelo menos 1.")
        if self.instance.pk:
            inscritos = self.instance.inscricoes.count()
            if vagas < inscritos:
                raise ValidationError(
                    f"Esta aula já tem {inscritos} inscritos. As vagas não podem ser menos que isso."
                )
        return vagas


# ============================================================ AUTOCADASTRO

class CadastroBaseForm(BootstrapFormMixin, forms.Form):
    """Campos e regras em comum do autocadastro de aluno e de instrutor."""

    nome = forms.CharField(label="Nome completo", max_length=100)
    email = forms.EmailField(label="E-mail")
    username = forms.CharField(
        label="Usuário de acesso (login)",
        max_length=150,
        validators=[UnicodeUsernameValidator()],
        help_text="Letras, números e os símbolos @ . + - _ (sem espaços).",
    )
    password = forms.CharField(
        label="Senha",
        widget=forms.PasswordInput(),
        help_text="Mínimo de 8 caracteres. Não pode ser muito comum nem só números.",
    )
    password2 = forms.CharField(label="Confirme a senha", widget=forms.PasswordInput())

    def clean_nome(self):
        nome = " ".join(self.cleaned_data["nome"].split())
        if len(nome) < 3:
            raise ValidationError("Informe o nome completo.")
        return nome

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("Já existe um usuário com este nome.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if (Aluno.objects.filter(email__iexact=email).exists()
                or Instrutor.objects.filter(email__iexact=email).exists()):
            raise ValidationError("Já existe um cadastro com este e-mail. Procure a recepção da academia.")
        return email

    def clean(self):
        dados = super().clean()
        senha = dados.get("password")
        senha2 = dados.get("password2")
        if senha and senha2 and senha != senha2:
            self.add_error("password2", "As senhas não são iguais.")
        elif senha:
            usuario_temporario = User(username=dados.get("username", ""), email=dados.get("email", ""))
            try:
                validate_password(senha, user=usuario_temporario)
            except ValidationError as erro:
                self.add_error("password", erro)
        return dados

    def _criar_usuario(self):
        dados = self.cleaned_data
        usuario = User(
            username=dados["username"],
            email=dados["email"],
            first_name=dados["nome"].split()[0],
        )
        usuario.set_password(dados["password"])  # guarda a senha com hash
        usuario.save()
        return usuario


class CadastroAlunoForm(CadastroBaseForm):
    @transaction.atomic
    def save(self):
        usuario = self._criar_usuario()
        return Aluno.objects.create(
            usuario=usuario,
            nome=self.cleaned_data["nome"],
            email=self.cleaned_data["email"],
        )


class CadastroInstrutorForm(CadastroBaseForm):
    especialidade = forms.CharField(
        label="Especialidade",
        max_length=100,
        help_text="Ex: Musculação, Funcional, Natação",
    )
    field_order = ["nome", "email", "especialidade", "username", "password", "password2"]

    @transaction.atomic
    def save(self):
        usuario = self._criar_usuario()
        return Instrutor.objects.create(
            usuario=usuario,
            nome=self.cleaned_data["nome"],
            email=self.cleaned_data["email"],
            especialidade=self.cleaned_data["especialidade"],
            aprovado=False,  # só entra depois que o administrador aprovar
        )

# ============================================================ RECUPERAÇÃO DE SENHA

class RecuperarSenhaForm(BootstrapFormMixin, PasswordResetForm):
    """Pede o e-mail cadastrado (visual do Bootstrap)."""


class NovaSenhaForm(BootstrapFormMixin, SetPasswordForm):
    """Nova senha, com as mesmas regras de senha do cadastro."""