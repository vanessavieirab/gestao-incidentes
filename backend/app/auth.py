"""Sessão por cookie HttpOnly e regras de permissão por perfil."""

from datetime import timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select

from .config import config
from .db import Session, agora, obter_db
from .models import Registro, Usuario

COOKIE = "sessao"
Db = Annotated[Session, Depends(obter_db)]


def iniciar_sessao(resposta: Response, usuario: Usuario) -> None:
    cfg = config()
    validade = timedelta(hours=cfg.sessao_horas)
    token = jwt.encode({"sub": str(usuario.id), "exp": agora() + validade}, cfg.segredo_sessao, algorithm="HS256")
    resposta.set_cookie(
        COOKIE, token, max_age=int(validade.total_seconds()),
        httponly=True, secure=cfg.producao, samesite="lax", path="/",
    )


def usuario_atual(request: Request, db: Db) -> Usuario:
    try:
        dados = jwt.decode(
            request.cookies.get(COOKIE, ""), config().segredo_sessao,
            algorithms=["HS256"], options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Faça login para continuar.") from None
    usuario = db.get(Usuario, int(dados["sub"]))
    if not usuario:
        raise HTTPException(401, "Faça login para continuar.")
    return usuario


Logado = Annotated[Usuario, Depends(usuario_atual)]


def exigir(*perfis: str):
    def _checar(usuario: Logado) -> Usuario:
        if usuario.perfil not in perfis:
            raise HTTPException(403, "Seu perfil não permite esta ação.")
        return usuario
    return _checar


Analista = Annotated[Usuario, Depends(exigir("Analista", "Administrador"))]
Admin = Annotated[Usuario, Depends(exigir("Administrador"))]


def pode_editar(usuario: Usuario, registro: Registro) -> bool:
    """O perfil Padrão só edita o que ele mesmo abriu, enquanto estiver pendente."""
    if usuario.perfil in ("Analista", "Administrador"):
        return True
    return registro.aberto_por_id == usuario.id and registro.status == "Pendente"


def obter_ou_criar(db: Session, email: str, nome: str) -> Usuario:
    email = email.lower()
    usuario = db.scalar(select(Usuario).where(Usuario.email == email))
    if not usuario:
        usuario = Usuario(email=email, nome=nome or email, perfil="Padrão")
        db.add(usuario)
    if email in config().admins:
        usuario.perfil = "Administrador"
    db.commit()
    return usuario
