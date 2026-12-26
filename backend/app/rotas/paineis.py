"""Relatório de pendências e painel de indicadores."""

from collections import Counter, defaultdict

from fastapi import APIRouter
from sqlalchemy.orm import selectinload

from ..auth import Db, Logado
from ..catalogo import PRIORIDADES
from ..config import config
from ..consultas import FiltrosDep, Tipo, do_tipo
from ..db import agora
from ..models import Registro

rotas = APIRouter(prefix="/api")


@rotas.get("/relatorios/{tipo}")
def pendentes(tipo: Tipo, _: Logado, db: Db):
    momento = agora()
    consulta = (
        do_tipo(tipo).where(Registro.status == "Pendente")
        .options(selectinload(Registro.relatos)).order_by(Registro.inicio.desc())
    )
    return [
        {
            "id": r.id, "codigo": r.codigo, "prioridade": r.prioridade, "time_atuacao": r.time_atuacao,
            "descricao": next((x.texto for x in r.relatos if x.texto), r.titulo)[:200],
            "ultima_notificacao": r.ultima_notificacao, "inicio": r.inicio,
            "aging_dias": max(0, (momento - r.inicio).days),
        }
        for r in db.scalars(consulta)
    ]


def _media(valores: list[float]) -> float:
    return round(sum(valores) / len(valores), 1) if valores else 0.0


def _ordenado(contagem: Counter, limite: int | None = None) -> list[dict]:
    return [{"nome": n, "valor": v} for n, v in contagem.most_common(limite)]


def calcular(registros: list[Registro]) -> dict:
    momento, tz = agora(), config().tz
    ativos = [r for r in registros if r.status == "Pendente"]
    prioridade, origem = Counter(), Counter({"Interno": 0, "Externo": 0})
    causa, produto = Counter(), Counter()
    horas, horas_prioridade, horas_time = [], defaultdict(list), defaultdict(list)
    meses: Counter = Counter()
    for r in registros:
        prioridade[r.prioridade] += 1
        origem[r.origem] += 1
        if r.causa:
            causa[r.causa] += 1
        produto.update(r.valores("produto"))
        meses[r.inicio.astimezone(tz).strftime("%Y-%m")] += 1
        if r.fim:
            h = (r.fim - r.inicio).total_seconds() / 3600
            horas.append(h)
            horas_prioridade[r.prioridade].append(h)
            horas_time[r.time_atuacao].append(h)
    total = len(registros)
    return {
        "total": total,
        "ativos": len(ativos),
        "crises": sum(r.crise for r in registros),
        "crises_ativas": sum(r.crise for r in ativos),
        "tempo_medio_horas": _media(horas),
        "aging_horas": _media([(momento - r.inicio).total_seconds() / 3600 for r in ativos]),
        "por_origem": [{"nome": n, "valor": v} for n, v in origem.items()],
        "por_produto": _ordenado(produto),
        "por_causa": _ordenado(causa, 10),
        "percentual_prioridade": [
            {"nome": p, "valor": round(100 * prioridade[p] / total, 1) if total else 0} for p in PRIORIDADES
        ],
        "tempo_por_prioridade": [{"nome": p, "valor": _media(horas_prioridade[p])} for p in PRIORIDADES],
        "tempo_por_time": sorted(
            ({"nome": t, "valor": _media(v)} for t, v in horas_time.items()), key=lambda x: -x["valor"]
        ),
        "por_mes": dict(meses),
    }


def _meses_continuos(chaves: set[str]) -> list[str]:
    """Inclui os meses sem registro, para a evolução não esconder lacunas."""
    if not chaves:
        return []
    (ano, mes), fim = map(int, min(chaves).split("-")), max(chaves)
    saida = []
    while (chave := f"{ano:04d}-{mes:02d}") <= fim:
        saida.append(chave)
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
    return saida


@rotas.get("/indicadores")
def indicadores(filtros: FiltrosDep, _: Logado, db: Db):
    dados = {
        tipo: calcular(list(db.scalars(filtros.aplicar(do_tipo(tipo)).options(selectinload(Registro.marcadores)))))
        for tipo in ("problema", "incidente")
    }
    inc, prob = dados["incidente"].pop("por_mes"), dados["problema"].pop("por_mes")
    evolucao = [
        {"mes": m, "incidentes": inc.get(m, 0), "problemas": prob.get(m, 0)}
        for m in _meses_continuos(set(inc) | set(prob))
    ]
    return dados | {"evolucao_mensal": evolucao}
