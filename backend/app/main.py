from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import models  # noqa: F401  (registra as tabelas)
from .config import config
from .db import Base, engine
from .rotas import acesso, paineis, registros


@asynccontextmanager
async def ciclo(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


_docs = None if config().producao else "/docs"
app = FastAPI(title="Gestão de Incidentes e Problemas", lifespan=ciclo, docs_url=_docs, redoc_url=None,
              openapi_url=None if config().producao else "/openapi.json")
app.include_router(acesso.rotas)
app.include_router(registros.rotas)
app.include_router(paineis.rotas)


@app.exception_handler(RequestValidationError)
async def validacao(_: Request, erro: RequestValidationError):
    """Devolve uma mensagem legível em vez da lista técnica do Pydantic."""
    primeiro = erro.errors()[0]
    campo = ".".join(str(p) for p in primeiro["loc"] if p not in ("body", "query"))
    mensagem = primeiro["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": f"{campo}: {mensagem}" if campo else mensagem}, status_code=422)


@app.get("/api/saude")
def saude():
    return {"ok": True}
