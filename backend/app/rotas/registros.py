"""Incidentes e problemas: cadastro, consulta, fechamento, comentários e exportação."""

import csv
import io
import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from .. import azure, catalogo, correio
from ..auth import Admin, Analista, Db, Logado, pode_editar
from ..config import config
from ..consultas import FiltrosDep, Tipo, do_tipo
from ..db import Session, agora
from ..models import Comentario, Imagem, Log, Marcador, Registro, Relato, Usuario
from ..schemas import ComentarioEntrada, Fechamento, RegistroEntrada

rotas = APIRouter(prefix="/api")
POR_PAGINA = 20
LIMITE_IMAGEM = 5 * 1024 * 1024
CARREGAR = (
    selectinload(Registro.marcadores), selectinload(Registro.problema),
    selectinload(Registro.aberto_por), selectinload(Registro.encerrado_por),
)


def resumo(r: Registro) -> dict:
    return {
        "id": r.id, "tipo": r.tipo, "codigo": r.codigo, "titulo": r.titulo, "status": r.status,
        "prioridade": r.prioridade, "divisao": r.divisao, "produtos": r.valores("produto"),
        "time_atuacao": r.time_atuacao, "crise": r.crise, "criado_em": r.criado_em, "inicio": r.inicio,
        "fim": r.fim, "duracao_horas": r.duracao_horas,
        "problema": {"id": r.problema.id, "codigo": r.problema.codigo} if r.problema else None,
    }


def detalhe(r: Registro, u: Usuario) -> dict:
    return resumo(r) | {
        "origem": r.origem, "detectado_por": r.detectado_por, "estados": r.valores("estado"),
        "etapas": r.valores("etapa"), "thread": r.thread, "card_id": r.card_id,
        "acoes_imediatas": r.acoes_imediatas, "aberto_por": r.aberto_por.email,
        "encerrado_por": r.encerrado_por.email if r.encerrado_por else None,
        "causa": r.causa, "causa_detalhe": r.causa_detalhe, "conclusao": r.conclusao,
        "solucao_final": r.solucao_final, "ultima_notificacao": r.ultima_notificacao,
        "relatos": [{"texto": x.texto, "imagem_id": x.imagem_id} for x in r.relatos],
        "comentarios": [
            {"id": c.id, "texto": c.texto, "autor": c.autor.nome, "criado_em": c.criado_em} for c in r.comentarios
        ],
        "azure": {"status": r.azure_status, "id": r.azure_id, "url": r.azure_url, "erro": r.azure_erro},
        "pode": {
            "editar": pode_editar(u, r),
            "fechar": u.perfil != "Padrão" and r.status == "Pendente",
            "excluir": u.perfil == "Administrador",
            "notificar": u.perfil != "Padrão",
        },
    }


def buscar(db: Session, registro_id: int) -> Registro:
    registro = db.get(Registro, registro_id)
    if not registro:
        raise HTTPException(404, "Registro não encontrado.")
    return registro


def preencher(db: Session, registro: Registro, dados: RegistroEntrada, usuario: Usuario) -> None:
    if dados.problema_id is not None:
        problema = db.get(Registro, dados.problema_id)
        if registro.tipo != "incidente" or not problema or problema.tipo != "problema":
            raise HTTPException(422, "O problema vinculado não existe.")
    if registro.fim and dados.inicio > registro.fim:
        raise HTTPException(422, "O início não pode ser depois do término.")
    # Só aceita imagens enviadas por esta pessoa ou que já estavam no registro.
    atuais = {r.imagem_id for r in registro.relatos}
    for relato in dados.relatos:
        if relato.imagem_id and relato.imagem_id not in atuais:
            imagem = db.get(Imagem, relato.imagem_id)
            if not imagem or imagem.enviado_por_id != usuario.id:
                raise HTTPException(422, "Imagem do relato não encontrada.")

    listas = {"produto": dados.produtos, "estado": dados.estados, "etapa": dados.etapas}
    for campo, valor in dados.model_dump(exclude={"produtos", "estados", "etapas", "relatos"}).items():
        setattr(registro, campo, valor)
    antigos = {(m.grupo, m.valor): m for m in registro.marcadores}
    registro.marcadores = [
        antigos.get((g, v)) or Marcador(grupo=g, valor=v) for g, valores in listas.items() for v in valores
    ]
    registro.relatos = [Relato(texto=r.texto, imagem_id=r.imagem_id) for r in dados.relatos]


@rotas.get("/registros/{tipo}")
def listar(tipo: Tipo, filtros: FiltrosDep, _: Logado, db: Db, pagina: int = Query(1, ge=1)):
    consulta = filtros.aplicar(do_tipo(tipo))
    total = db.scalar(select(func.count()).select_from(consulta.subquery()))
    itens = db.scalars(
        consulta.options(*CARREGAR).order_by(Registro.sequencia.desc())
        .offset((pagina - 1) * POR_PAGINA).limit(POR_PAGINA)
    )
    return {"total": total, "paginas": max(1, -(-total // POR_PAGINA)), "itens": [resumo(r) for r in itens]}


def _celula(valor) -> str:
    """Evita que o Excel interprete um texto digitado por alguém como fórmula."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


@rotas.get("/registros/{tipo}/exportar")
def exportar(tipo: Tipo, filtros: FiltrosDep, _: Logado, db: Db):
    def data(d):
        return d.astimezone(config().tz).strftime("%d/%m/%Y %H:%M") if d else ""

    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";")
    escritor.writerow([
        "ID", "Título", "Status", "Prioridade", "Crise", "Divisão", "Produto(s)", "Time de atuação", "Origem",
        "Detectado por", "Estados", "Etapas", "Problema vinculado", "Criação", "Início", "Término",
        "Duração (h)", "Causa", "Conclusão", "Solução final", "Aberto por", "Encerrado por", "Azure DevOps",
    ])
    consulta = filtros.aplicar(do_tipo(tipo)).options(*CARREGAR).order_by(Registro.sequencia.desc())
    for r in db.scalars(consulta):
        duracao = "" if r.duracao_horas is None else f"{r.duracao_horas:.2f}".replace(".", ",")
        escritor.writerow([_celula(v) for v in (
            r.codigo, r.titulo, r.status, r.prioridade, "Sim" if r.crise else "Não", r.divisao,
            ", ".join(r.valores("produto")), r.time_atuacao, r.origem, r.detectado_por,
            ", ".join(r.valores("estado")), ", ".join(r.valores("etapa")),
            r.problema.codigo if r.problema else "", data(r.criado_em), data(r.inicio), data(r.fim), duracao,
            r.causa, r.conclusao, r.solucao_final, r.aberto_por.email,
            r.encerrado_por.email if r.encerrado_por else "", r.azure_id,
        )])
    # O BOM faz o Excel reconhecer os acentos.
    return Response(
        "\ufeff" + saida.getvalue(), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{tipo}s.csv"'},
    )


@rotas.get("/problemas-opcoes")
def opcoes_problemas(_: Logado, db: Db):
    linhas = db.execute(
        select(Registro.id, Registro.codigo, Registro.titulo)
        .where(Registro.tipo == "problema").order_by(Registro.sequencia.desc())
    )
    return [{"id": x.id, "codigo": x.codigo, "titulo": x.titulo} for x in linhas]


@rotas.post("/registros/{tipo}", status_code=201)
def criar(tipo: Tipo, dados: RegistroEntrada, usuario: Logado, db: Db, tarefas: BackgroundTasks):
    for _ in range(5):
        sequencia = (db.scalar(select(func.max(Registro.sequencia)).where(Registro.tipo == tipo)) or 0) + 1
        ano = agora().astimezone(config().tz).strftime("%y")
        registro = Registro(tipo=tipo, sequencia=sequencia, codigo=f"{ano}{sequencia:03d}", aberto_por_id=usuario.id)
        preencher(db, registro, dados, usuario)
        db.add(registro)
        try:
            db.commit()
            break
        except IntegrityError:  # outra pessoa pegou o mesmo número; tenta o próximo
            db.rollback()
    else:
        raise HTTPException(409, "Não foi possível gerar o número do registro. Tente novamente.")

    if azure.regra_ativa(db, registro) and azure.reservar(db, registro):
        tarefas.add_task(azure.criar_bug, registro.id)
    tarefas.add_task(correio.enviar_abertura, registro.id)
    return detalhe(registro, usuario)


@rotas.get("/registro/{registro_id}")
def obter(registro_id: int, usuario: Logado, db: Db):
    return detalhe(buscar(db, registro_id), usuario)


@rotas.put("/registro/{registro_id}")
def editar(registro_id: int, dados: RegistroEntrada, usuario: Logado, db: Db):
    registro = buscar(db, registro_id)
    if not pode_editar(usuario, registro):
        raise HTTPException(403, "Seu perfil não permite editar este registro.")
    preencher(db, registro, dados, usuario)
    db.commit()
    return detalhe(registro, usuario)


@rotas.delete("/registro/{registro_id}", status_code=204)
def excluir(registro_id: int, admin: Admin, db: Db):
    registro = buscar(db, registro_id)
    db.add(Log(acao=f"Exclusão de {registro.tipo}", detalhe=f"#{registro.codigo} {registro.titulo}",
               usuario_email=admin.email))
    db.delete(registro)
    db.commit()


@rotas.post("/registro/{registro_id}/fechar")
def fechar(registro_id: int, dados: Fechamento, usuario: Analista, db: Db):
    registro = buscar(db, registro_id)
    if registro.status != "Pendente":
        raise HTTPException(409, "Este registro já foi encerrado.")
    if dados.fim < registro.inicio:
        raise HTTPException(422, "O término não pode ser antes do início.")
    if dados.conclusao not in catalogo.CONCLUSOES[registro.tipo]:
        raise HTTPException(422, "Conclusão inválida.")
    for campo, valor in dados.model_dump().items():
        setattr(registro, campo, valor)
    registro.status = "Resolvido"
    registro.encerrado_por = usuario
    db.commit()
    return detalhe(registro, usuario)


@rotas.post("/registro/{registro_id}/comentarios", status_code=201)
def comentar(registro_id: int, dados: ComentarioEntrada, usuario: Logado, db: Db):
    registro = buscar(db, registro_id)
    registro.comentarios.append(Comentario(texto=dados.texto, autor=usuario))
    db.commit()
    return detalhe(registro, usuario)


def _enviar(db: Session, registro: Registro, assunto: str) -> None:
    try:
        correio.enviar(db, registro, assunto)
    except correio.EmailIndisponivel as erro:
        raise HTTPException(503, str(erro)) from None


@rotas.post("/registro/{registro_id}/reenviar-abertura", status_code=204)
def reenviar_abertura(registro_id: int, _: Analista, db: Db):
    registro = buscar(db, registro_id)
    _enviar(db, registro, correio.assunto_abertura(registro))


@rotas.post("/registro/{registro_id}/notificar")
def notificar(registro_id: int, _: Analista, db: Db):
    registro = buscar(db, registro_id)
    if registro.status != "Pendente":
        raise HTTPException(409, "Este registro já foi encerrado.")
    _enviar(db, registro, f"Pendência de {registro.tipo}")
    registro.ultima_notificacao = agora()
    db.commit()
    return {"ultima_notificacao": registro.ultima_notificacao}


@rotas.post("/registro/{registro_id}/azure", status_code=202)
def tentar_azure(registro_id: int, usuario: Analista, db: Db, tarefas: BackgroundTasks):
    registro = buscar(db, registro_id)
    if not azure.regra_ativa(db, registro):
        raise HTTPException(409, "A equipe não tem integração ativa para este tipo de registro.")
    if not azure.reservar(db, registro):
        raise HTTPException(409, "O Work Item já existe ou está sendo criado.")
    tarefas.add_task(azure.criar_bug, registro.id)
    return detalhe(registro, usuario)


def _tipo_imagem(dados: bytes) -> str | None:
    if dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if dados.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "image/webp"
    return None


@rotas.post("/imagens", status_code=201)
def enviar_imagem(arquivo: UploadFile, usuario: Logado, db: Db):
    dados = arquivo.file.read(LIMITE_IMAGEM + 1)
    if len(dados) > LIMITE_IMAGEM:
        raise HTTPException(413, "A imagem deve ter no máximo 5 MB.")
    tipo = _tipo_imagem(dados)
    if not tipo:
        raise HTTPException(415, "Envie uma imagem PNG, JPEG ou WebP.")
    imagem = Imagem(id=uuid.uuid4().hex, tipo_mime=tipo, conteudo=dados, enviado_por_id=usuario.id)
    db.add(imagem)
    db.commit()
    return {"id": imagem.id}


@rotas.get("/imagens/{imagem_id}")
def ver_imagem(imagem_id: str, _: Logado, db: Db):
    imagem = db.get(Imagem, imagem_id)
    if not imagem:
        raise HTTPException(404, "Imagem não encontrada.")
    return Response(imagem.conteudo, media_type=imagem.tipo_mime, headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=3600",
    })
