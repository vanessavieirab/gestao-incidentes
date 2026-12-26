"""E-mails de abertura e de notificação de pendências."""

import logging
import smtplib
from email.message import EmailMessage

from .config import config
from .db import Sessao, Session
from .models import Equipe, Registro

log = logging.getLogger(__name__)


class EmailIndisponivel(Exception):
    pass


def enviar(db: Session, registro: Registro, assunto: str) -> None:
    cfg = config()
    if not (cfg.smtp_host and cfg.smtp_remetente):
        raise EmailIndisponivel("O envio de e-mail não está configurado (SMTP_HOST e SMTP_REMETENTE).")
    equipe = db.get(Equipe, registro.time_atuacao)
    destinos = [e.strip() for e in (equipe.emails if equipe else "").split(",") if e.strip()]
    if not destinos:
        raise EmailIndisponivel(f"A equipe {registro.time_atuacao} não tem e-mails cadastrados.")

    msg = EmailMessage()
    msg["Subject"] = " ".join(f"{assunto} #{registro.codigo}: {registro.titulo}".split())
    msg["From"] = cfg.smtp_remetente
    msg["To"] = ", ".join(destinos)
    msg.set_content(
        f"{assunto}\n\n"
        f"Título: {registro.titulo}\n"
        f"Prioridade: {registro.prioridade}\n"
        f"Time de atuação: {registro.time_atuacao}\n"
        f"Produto(s): {', '.join(registro.valores('produto'))}\n"
        f"Início: {registro.inicio.astimezone(cfg.tz):%d/%m/%Y %H:%M}\n"
        f"Status: {registro.status}\n\n"
        f"{cfg.app_url}/{registro.tipo}s?id={registro.id}\n"
    )
    try:
        with smtplib.SMTP(cfg.smtp_host, cfg.smtp_porta, timeout=15) as smtp:
            if cfg.smtp_usuario:
                smtp.starttls()
                smtp.login(cfg.smtp_usuario, cfg.smtp_senha)
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException) as erro:
        log.warning("Falha no envio de e-mail: %s", type(erro).__name__)
        raise EmailIndisponivel("O servidor de e-mail recusou o envio.") from None


def assunto_abertura(registro: Registro) -> str:
    return "Novo incidente" if registro.tipo == "incidente" else "Novo problema"


def enviar_abertura(registro_id: int) -> None:
    """Envio automático na abertura. Uma falha aqui não impede o registro."""
    with Sessao() as db:
        registro = db.get(Registro, registro_id)
        if registro:
            try:
                enviar(db, registro, assunto_abertura(registro))
            except EmailIndisponivel as erro:
                log.info("E-mail de abertura não enviado: %s", erro)
