"""Filtros compartilhados entre listagem, exportação e indicadores."""

from datetime import date, datetime, time, timedelta
from typing import Annotated, Literal

from fastapi import Depends, Query
from sqlalchemy import Select, or_, select

from .config import config
from .models import Marcador, Registro, Relato

Tipo = Literal["incidente", "problema"]


class Filtros:
    def __init__(
        self,
        codigo: str = "",
        palavra: str = "",
        problema_id: int | None = None,
        de: date | None = None,
        ate: date | None = None,
        crise: bool = False,
        prioridade: str = "",
        divisao: str = "",
        status: str = "",
        produto: Annotated[list[str] | None, Query()] = None,
        time_atuacao: str = "",
        detectado_por: str = "",
        estado: str = "",
        origem: str = "",
        causa: str = "",
        etapa: str = "",
        aberto_por: int | None = None,
        encerrado_por: int | None = None,
    ):
        self.__dict__.update({k: v for k, v in locals().items() if k != "self"})

    def aplicar(self, consulta: Select) -> Select:
        for campo in ("prioridade", "divisao", "status", "time_atuacao", "detectado_por", "origem", "causa"):
            if valor := getattr(self, campo):
                consulta = consulta.where(getattr(Registro, campo) == valor)
        for campo, coluna in (
            ("problema_id", Registro.problema_id),
            ("aberto_por", Registro.aberto_por_id),
            ("encerrado_por", Registro.encerrado_por_id),
        ):
            if (valor := getattr(self, campo)) is not None:
                consulta = consulta.where(coluna == valor)
        for grupo, valores in (
            ("produto", self.produto or []),
            ("estado", [self.estado] if self.estado else []),
            ("etapa", [self.etapa] if self.etapa else []),
        ):
            if valores:
                consulta = consulta.where(
                    Registro.marcadores.any((Marcador.grupo == grupo) & Marcador.valor.in_(valores))
                )
        if self.codigo:
            consulta = consulta.where(Registro.codigo.contains(self.codigo.strip().lstrip("#"), autoescape=True))
        if self.palavra:
            termo = self.palavra.strip()
            consulta = consulta.where(
                or_(
                    Registro.titulo.icontains(termo, autoescape=True),
                    Registro.acoes_imediatas.icontains(termo, autoescape=True),
                    Registro.relatos.any(Relato.texto.icontains(termo, autoescape=True)),
                )
            )
        if self.crise:
            consulta = consulta.where(Registro.crise.is_(True))
        tz = config().tz
        if self.de:
            consulta = consulta.where(Registro.inicio >= datetime.combine(self.de, time.min, tz))
        if self.ate:
            consulta = consulta.where(Registro.inicio < datetime.combine(self.ate + timedelta(days=1), time.min, tz))
        return consulta


FiltrosDep = Annotated[Filtros, Depends()]


def do_tipo(tipo: str) -> Select:
    return select(Registro).where(Registro.tipo == tipo)
