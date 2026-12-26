from datetime import timedelta
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, StringConstraints, field_validator, model_validator

from . import catalogo as c
from .db import agora

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]
Curto = Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)]


def _um_de(valor: str, opcoes) -> str:
    if valor not in opcoes:
        raise ValueError("opção inválida")
    return valor


def _varios_de(valores: list[str], opcoes) -> list[str]:
    if not valores:
        raise ValueError("escolha ao menos uma opção")
    for v in valores:
        _um_de(v, opcoes)
    return list(dict.fromkeys(valores))


class RelatoEntrada(BaseModel):
    texto: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20000)] = ""
    imagem_id: str | None = None

    @model_validator(mode="after")
    def _um_conteudo(self):
        if bool(self.texto) == bool(self.imagem_id):
            raise ValueError("cada bloco do relato deve ter um texto ou uma imagem")
        return self


class RegistroEntrada(BaseModel):
    titulo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    prioridade: str
    divisao: str
    produtos: list[str]
    inicio: AwareDatetime
    detectado_por: str
    origem: str
    time_atuacao: str
    thread: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    estados: list[str]
    card_id: Curto = ""
    etapas: list[str]
    problema_id: int | None = None
    relatos: Annotated[list[RelatoEntrada], ...]
    acoes_imediatas: Texto
    crise: bool = False

    @field_validator("prioridade")
    @classmethod
    def _prioridade(cls, v):
        return _um_de(v, c.PRIORIDADES)

    @field_validator("divisao")
    @classmethod
    def _divisao(cls, v):
        return _um_de(v, c.DIVISOES)

    @field_validator("detectado_por")
    @classmethod
    def _detectado(cls, v):
        return _um_de(v, c.DETECTADO_POR)

    @field_validator("origem")
    @classmethod
    def _origem(cls, v):
        return _um_de(v, c.ORIGENS)

    @field_validator("time_atuacao")
    @classmethod
    def _time(cls, v):
        return _um_de(v, c.TIMES)

    @field_validator("estados")
    @classmethod
    def _estados(cls, v):
        return _varios_de(v, c.ESTADOS)

    @field_validator("etapas")
    @classmethod
    def _etapas(cls, v):
        return _varios_de(v, c.ETAPAS)

    @field_validator("inicio")
    @classmethod
    def _inicio(cls, v):
        if v > agora() + timedelta(minutes=5):
            raise ValueError("a data de início não pode estar no futuro")
        return v

    @field_validator("relatos")
    @classmethod
    def _relatos(cls, v):
        if not v or len(v) > 30:
            raise ValueError("informe de 1 a 30 blocos")
        return v

    @model_validator(mode="after")
    def _produtos(self):
        self.produtos = _varios_de(self.produtos, c.DIVISOES[self.divisao])
        return self


class Fechamento(BaseModel):
    fim: AwareDatetime
    causa: str
    causa_detalhe: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    conclusao: str
    solucao_final: Texto

    @model_validator(mode="after")
    def _causa(self):
        _um_de(self.causa, c.CAUSAS)
        if self.causa == c.CAUSA_OUTRO and not self.causa_detalhe:
            raise ValueError("especifique a causa")
        if self.fim > agora() + timedelta(minutes=5):
            raise ValueError("a data de término não pode estar no futuro")
        return self


class ComentarioEntrada(BaseModel):
    texto: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class PerfilEntrada(BaseModel):
    perfil: Literal["Padrão", "Analista", "Administrador"]


class NomeEntrada(BaseModel):
    nome: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]


class EquipeEntrada(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    azure_ativo: bool = False
    azure_projeto: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""
    azure_area: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    azure_tipos: Literal["incidente", "problema", "ambos"] = "ambos"
    emails: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""

    @model_validator(mode="after")
    def _regras(self):
        if self.azure_ativo and not self.azure_projeto:
            raise ValueError("informe o projeto do Azure DevOps")
        for e in filter(None, (x.strip() for x in self.emails.split(","))):
            if e.count("@") != 1 or any(ch.isspace() for ch in e):
                raise ValueError(f"e-mail inválido: {e}")
        return self


class EquipeSaida(EquipeEntrada):
    time: str
