"""Login, perfil próprio, usuários e regras das equipes."""

from fastapi import APIRouter, HTTPException, Query, Response
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from pydantic import BaseModel
from sqlalchemy import func, or_, select

from .. import catalogo
from ..auth import COOKIE, Admin, Db, Logado, iniciar_sessao, obter_ou_criar
from ..config import config
from ..models import Equipe, Log, Usuario
from ..schemas import EquipeEntrada, EquipeSaida, NomeEntrada, PerfilEntrada

rotas = APIRouter(prefix="/api")


def dados_usuario(u: Usuario) -> dict:
    return {"id": u.id, "email": u.email, "nome": u.nome, "perfil": u.perfil}


class LoginGoogle(BaseModel):
    credencial: str


class LoginDemo(BaseModel):
    email: str


@rotas.get("/acesso/opcoes")
def opcoes(db: Db):
    cfg = config()
    demo = []
    if cfg.login_demo:
        demo = [dados_usuario(u) for u in db.scalars(
            select(Usuario).where(Usuario.email.endswith("@exemplo.com")).order_by(Usuario.id).limit(3)
        )]
    return {"google_client_id": cfg.google_client_id, "demo": demo}


@rotas.post("/acesso/google")
def entrar_google(dados: LoginGoogle, resposta: Response, db: Db):
    cfg = config()
    if not cfg.google_client_id:
        raise HTTPException(503, "O login com Google não está configurado.")
    try:
        # Confere assinatura, validade, emissor e se o token foi emitido para este aplicativo.
        info = id_token.verify_oauth2_token(dados.credencial, google_requests.Request(), cfg.google_client_id)
    except (ValueError, GoogleAuthError):
        raise HTTPException(401, "Não foi possível validar o login com o Google.") from None
    email = info.get("email", "").lower()
    if not email or not info.get("email_verified"):
        raise HTTPException(403, "Sua conta Google não tem um e-mail verificado.")
    dominio = email.rsplit("@", 1)[-1]
    if email not in cfg.admins and (cfg.dominios and dominio not in cfg.dominios or cfg.producao and not cfg.dominios):
        raise HTTPException(403, "Este e-mail não tem acesso à aplicação.")
    usuario = obter_ou_criar(db, email, info.get("name", ""))
    iniciar_sessao(resposta, usuario)
    return dados_usuario(usuario)


@rotas.post("/acesso/demo")
def entrar_demo(dados: LoginDemo, resposta: Response, db: Db):
    if not config().login_demo:
        raise HTTPException(404, "Não encontrado.")
    usuario = db.scalar(select(Usuario).where(Usuario.email == dados.email.lower()))
    if not usuario or not usuario.email.endswith("@exemplo.com"):
        raise HTTPException(403, "Usuário de demonstração inválido.")
    iniciar_sessao(resposta, usuario)
    return dados_usuario(usuario)


@rotas.post("/acesso/sair", status_code=204)
def sair(resposta: Response):
    resposta.delete_cookie(COOKIE, path="/")


@rotas.get("/eu")
def eu(usuario: Logado):
    return dados_usuario(usuario)


@rotas.patch("/eu")
def alterar_nome(dados: NomeEntrada, usuario: Logado, db: Db):
    usuario.nome = dados.nome
    db.commit()
    return dados_usuario(usuario)


@rotas.get("/catalogo")
def obter_catalogo(usuario: Logado, db: Db):
    pessoas = db.execute(select(Usuario.id, Usuario.nome).order_by(Usuario.nome)).all()
    return catalogo.como_dict() | {"pessoas": [{"id": p.id, "nome": p.nome} for p in pessoas]}


@rotas.get("/usuarios")
def listar_usuarios(_: Admin, db: Db, busca: str = "", pagina: int = Query(1, ge=1)):
    consulta = select(Usuario)
    if busca.strip():
        termo = busca.strip()
        consulta = consulta.where(
            or_(Usuario.nome.icontains(termo, autoescape=True), Usuario.email.icontains(termo, autoescape=True))
        )
    total = db.scalar(select(func.count()).select_from(consulta.subquery()))
    itens = db.scalars(consulta.order_by(Usuario.nome, Usuario.id).offset((pagina - 1) * 6).limit(6))
    return {"total": total, "paginas": max(1, -(-total // 6)), "itens": [dados_usuario(u) for u in itens]}


@rotas.patch("/usuarios/{usuario_id}")
def alterar_perfil(usuario_id: int, dados: PerfilEntrada, admin: Admin, db: Db):
    alvo = db.get(Usuario, usuario_id)
    if not alvo:
        raise HTTPException(404, "Usuário não encontrado.")
    if alvo.id == admin.id:
        raise HTTPException(409, "Peça a outro administrador para alterar o seu próprio perfil.")
    db.add(Log(acao="Alteração de perfil", detalhe=f"{alvo.email}: {alvo.perfil} -> {dados.perfil}",
               usuario_email=admin.email))
    alvo.perfil = dados.perfil
    db.commit()
    return dados_usuario(alvo)


@rotas.get("/equipes")
def listar_equipes(_: Admin, db: Db):
    salvas = {e.time: e for e in db.scalars(select(Equipe))}
    padrao = EquipeEntrada().model_dump()
    cfg = config()
    return {
        "azure_configurado": bool(cfg.azure_org and cfg.azure_pat),
        "email_configurado": bool(cfg.smtp_host and cfg.smtp_remetente),
        "equipes": [
            EquipeSaida.model_validate(salvas[t]) if t in salvas else EquipeSaida(time=t, **padrao)
            for t in catalogo.TIMES
        ],
    }


@rotas.put("/equipes/{time}")
def salvar_equipe(time: str, dados: EquipeEntrada, admin: Admin, db: Db) -> EquipeSaida:
    if time not in catalogo.TIMES:
        raise HTTPException(404, "Equipe não encontrada.")
    equipe = db.merge(Equipe(time=time, **dados.model_dump()))
    db.add(Log(acao="Alteração de equipe", detalhe=time, usuario_email=admin.email))
    db.commit()
    return EquipeSaida.model_validate(equipe)
