from datetime import datetime, timezone

from sqlalchemy import DateTime, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

from .config import config


class Base(DeclarativeBase):
    pass


class DataUTC(TypeDecorator):
    """Grava em UTC e sempre devolve datas com fuso, inclusive no SQLite."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, valor: datetime | None, dialect):
        if valor is None:
            return None
        if valor.tzinfo is None:
            raise ValueError("Data sem fuso horário")
        return valor.astimezone(timezone.utc)

    def process_result_value(self, valor: datetime | None, dialect):
        if valor is None:
            return None
        return valor.replace(tzinfo=timezone.utc) if valor.tzinfo is None else valor.astimezone(timezone.utc)


_url = config().database_url
_sqlite = _url.startswith("sqlite")
engine = create_engine(_url, connect_args={"check_same_thread": False} if _sqlite else {}, pool_pre_ping=True)

if _sqlite:
    @event.listens_for(engine, "connect")
    def _ativar_fks(conexao, _):
        conexao.execute("PRAGMA foreign_keys=ON")

Sessao = sessionmaker(engine, expire_on_commit=False)


def agora() -> datetime:
    return datetime.now(timezone.utc)


def obter_db():
    with Sessao() as db:
        yield db


__all__ = ["Base", "DataUTC", "Session", "Sessao", "agora", "engine", "obter_db"]
