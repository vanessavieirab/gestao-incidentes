"""Criação de Work Items do tipo Bug no Azure DevOps."""

import logging
from datetime import timedelta
from html import escape
from urllib.parse import quote

import httpx
from sqlalchemy import or_, update

from .config import config
from .db import Sessao, Session, agora
from .models import Equipe, Registro

log = logging.getLogger(__name__)

PRIORIDADE = {"Crítico": 1, "Alto": 2, "Médio": 3, "Baixo": 4}
SEVERIDADE = {"Crítico": "1 - Critical", "Alto": "2 - High", "Médio": "3 - Medium", "Baixo": "4 - Low"}


def regra_ativa(db: Session, registro: Registro) -> Equipe | None:
    regra = db.get(Equipe, registro.time_atuacao)
    if regra and regra.azure_ativo and regra.azure_tipos in ("ambos", registro.tipo):
        return regra
    return None


def montar_campos(registro: Registro, regra: Equipe) -> list[dict]:
    link = f"{config().app_url}/{registro.tipo}s?id={registro.id}"
    linhas = [
        ("Registro", f"{registro.tipo.capitalize()} #{registro.codigo}"),
        ("Produto(s)", ", ".join(registro.valores("produto"))),
        ("Estados", ", ".join(registro.valores("estado"))),
        ("Etapas afetadas", ", ".join(registro.valores("etapa"))),
        ("Início", registro.inicio.astimezone(config().tz).strftime("%d/%m/%Y %H:%M")),
        ("Ações imediatas", registro.acoes_imediatas),
    ]
    html = "".join(f"<p><b>{escape(k)}:</b> {escape(v)}</p>" for k, v in linhas)
    html += "".join(f"<p>{escape(r.texto)}</p>" for r in registro.relatos if r.texto)
    html += f'<p><a href="{escape(link)}">Abrir na Gestão de Incidentes</a></p>'
    campos = {
        "System.Title": f"[{registro.tipo.capitalize()} #{registro.codigo}] {registro.titulo}"[:255],
        "Microsoft.VSTS.TCM.ReproSteps": html,
        "Microsoft.VSTS.Common.Priority": PRIORIDADE[registro.prioridade],
        "Microsoft.VSTS.Common.Severity": SEVERIDADE[registro.prioridade],
        "System.Tags": f"{registro.tipo}; gestao-incidentes",
    }
    if regra.azure_area:
        campos["System.AreaPath"] = regra.azure_area
    return [{"op": "add", "path": f"/fields/{k}", "value": v} for k, v in campos.items()]


def reservar(db: Session, registro: Registro) -> bool:
    """Marca a tentativa de forma atômica, para dois pedidos simultâneos não criarem dois bugs."""
    limite = agora() - timedelta(minutes=2)
    resultado = db.execute(
        update(Registro)
        .where(
            Registro.id == registro.id,
            Registro.azure_id.is_(None),
            or_(
                Registro.azure_status.is_(None),
                Registro.azure_status == "erro",
                Registro.azure_tentativa < limite,
            ),
        )
        .values(azure_status="pendente", azure_tentativa=agora(), azure_erro=None)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    db.refresh(registro)
    return resultado.rowcount == 1


def criar_bug(registro_id: int) -> None:
    """Roda depois da resposta; o resultado fica gravado no registro."""
    cfg = config()
    with Sessao() as db:
        registro = db.get(Registro, registro_id)
        if not registro or registro.azure_id:
            return
        regra = regra_ativa(db, registro)
        try:
            if not regra:
                raise RuntimeError("A equipe não tem integração ativa.")
            if not (cfg.azure_org and cfg.azure_pat):
                raise RuntimeError("Integração sem credenciais: defina AZURE_ORG e AZURE_PAT.")
            url = f"https://dev.azure.com/{quote(cfg.azure_org)}/{quote(regra.azure_projeto)}/_apis/wit/workitems/$Bug"
            resposta = httpx.post(
                url, params={"api-version": "7.1"}, json=montar_campos(registro, regra),
                headers={"Content-Type": "application/json-patch+json"}, auth=("", cfg.azure_pat), timeout=15,
            )
            # Com PAT inválido, o Azure pode responder 203 com uma página de login.
            if resposta.status_code != 200:
                raise RuntimeError(f"O Azure DevOps respondeu com o código {resposta.status_code}.")
            dados = resposta.json()
            registro.azure_id = int(dados["id"])
            registro.azure_url = (dados.get("_links", {}).get("html", {}) or {}).get("href")
            registro.azure_status, registro.azure_erro = "criado", None
        except Exception as erro:
            log.warning("Falha ao criar bug do registro %s: %s", registro_id, type(erro).__name__)
            registro.azure_status = "erro"
            registro.azure_erro = (
                str(erro) if isinstance(erro, RuntimeError) else "Não foi possível falar com o Azure DevOps."
            )
        db.commit()
