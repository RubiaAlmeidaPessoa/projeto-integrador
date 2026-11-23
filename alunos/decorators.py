from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render


def admin_required(view_func):
    """Só deixa entrar quem está logado E é administrador (staff)."""
    @wraps(view_func)
    @login_required(login_url="/login-admin/")
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapper


def aluno_required(view_func):
    """Só deixa entrar quem está logado E tem perfil de aluno."""
    @wraps(view_func)
    @login_required(login_url="/login-aluno/")
    def wrapper(request, *args, **kwargs):
        if not hasattr(request.user, "aluno"):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapper


def instrutor_required(view_func):
    """Só deixa entrar quem está logado, tem perfil de instrutor E foi aprovado."""
    @wraps(view_func)
    @login_required(login_url="/login-instrutor/")
    def wrapper(request, *args, **kwargs):
        instrutor = getattr(request.user, "instrutor", None)
        if instrutor is None:
            raise PermissionDenied
        if not instrutor.aprovado:
            return render(request, "alunos/aguardando_aprovacao.html", status=403)
        return view_func(request, *args, **kwargs)
    return wrapper