import os
import tempfile
from datetime import timedelta
from pathlib import Path

_pasta = tempfile.mkdtemp()
os.environ.update(
    DATABASE_URL=f"sqlite:///{Path(_pasta).as_posix()}/teste.db", SEGREDO_SESSAO="x" * 40, AMBIENTE="desenvolvimento",
    LOGIN_DEMO="true", GOOGLE_CLIENT_ID="cliente-teste", DOMINIOS_PERMITIDOS="exemplo.com",
    ADMIN_EMAILS="chefe@fora.com", AZURE_ORG="org", AZURE_PAT="pat-de-teste", SMTP_HOST="", SMTP_REMETENTE="",
)

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import azure, correio  # noqa: E402
from app.config import Config, config  # noqa: E402
from app.db import Base, Sessao, agora, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.rotas import acesso  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


@pytest.fixture(autouse=True)
def banco():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Sessao() as db:
        for nome, perfil in (("admin", "Administrador"), ("analista", "Analista"), ("padrao", "Padrão"), ("outro", "Padrão")):
            db.add(Usuario(email=f"{nome}@exemplo.com", nome=nome, perfil=perfil))
        db.commit()


def entrar(nome: str) -> TestClient:
    cliente = TestClient(app)
    assert cliente.post("/api/acesso/demo", json={"email": f"{nome}@exemplo.com"}).status_code == 200
    return cliente


def corpo(**extra) -> dict:
    return {
        "titulo": "Falha na API", "prioridade": "Alto", "divisao": "Soluções de Trânsito",
        "produtos": ["Aula Prática"], "inicio": (agora() - timedelta(hours=10)).isoformat(),
        "detectado_por": "NOC", "origem": "Interno", "time_atuacao": "Infraestrutura", "estados": ["PB", "PE"],
        "etapas": ["Envio"], "relatos": [{"texto": "Descrição da falha"}], "acoes_imediatas": "Acionado o time",
    } | extra


def fechamento(**extra) -> dict:
    return {
        "fim": (agora() - timedelta(hours=4)).isoformat(), "causa": "API - OUTROS",
        "conclusao": "Causa raiz", "solucao_final": "Corrigido",
    } | extra


def criar(cliente, tipo="incidente", **extra) -> dict:
    r = cliente.post(f"/api/registros/{tipo}", json=corpo(**extra))
    assert r.status_code == 201, r.text
    return r.json()


def test_exige_login():
    c = TestClient(app)
    for rota in ("/api/eu", "/api/registros/incidente", "/api/indicadores", "/api/relatorios/incidente",
                 "/api/usuarios", "/api/registros/incidente/exportar", "/api/imagens/x"):
        assert c.get(rota).status_code == 401, rota
    c.cookies.set("sessao", "token-falso")
    assert c.get("/api/eu").status_code == 401


def test_ciclo_completo_e_duracao():
    c = entrar("analista")
    r = criar(c)
    assert r["status"] == "Pendente" and r["duracao_horas"] is None
    assert r["codigo"].endswith("001") and criar(c)["codigo"].endswith("002")
    r = c.post(f"/api/registro/{r['id']}/fechar", json=fechamento()).json()
    assert r["status"] == "Resolvido" and r["duracao_horas"] == pytest.approx(6, abs=0.01)
    assert c.post(f"/api/registro/{r['id']}/fechar", json=fechamento()).status_code == 409


def test_validacoes():
    c = entrar("analista")
    ruins = [
        {"titulo": " "}, {"prioridade": "Urgente"}, {"produtos": []}, {"produtos": ["Civil/Criminal"]},
        {"estados": ["XX"]}, {"relatos": []}, {"inicio": (agora() + timedelta(days=1)).isoformat()},
        {"inicio": "2026-01-01T10:00:00"}, {"problema_id": 999},
    ]
    for ruim in ruins:
        assert c.post("/api/registros/incidente", json=corpo(**ruim)).status_code == 422, ruim
    r = criar(c)
    antes = (agora() - timedelta(hours=20)).isoformat()
    for ruim in ({"fim": antes}, {"causa": "Outro (Especifique)"}, {"conclusao": "Concluído"}):
        assert c.post(f"/api/registro/{r['id']}/fechar", json=fechamento(**ruim)).status_code == 422, ruim


def test_permissoes():
    padrao, outro, analista, admin = map(entrar, ("padrao", "outro", "analista", "admin"))
    r = criar(padrao)
    url = f"/api/registro/{r['id']}"
    assert padrao.put(url, json=corpo(titulo="Novo")).json()["titulo"] == "Novo"
    assert outro.put(url, json=corpo()).status_code == 403
    assert padrao.post(f"{url}/fechar", json=fechamento()).status_code == 403
    assert analista.delete(url).status_code == 403
    assert analista.get("/api/usuarios").status_code == 403
    assert padrao.get("/api/equipes").status_code == 403
    assert analista.post(f"{url}/fechar", json=fechamento()).status_code == 200
    assert padrao.put(url, json=corpo()).status_code == 403
    assert admin.delete(url).status_code == 204
    assert admin.get(url).status_code == 404


def test_perfis_de_usuario():
    admin, padrao = entrar("admin"), entrar("padrao")
    alvo = padrao.get("/api/eu").json()["id"]
    assert padrao.patch(f"/api/usuarios/{alvo}", json={"perfil": "Administrador"}).status_code == 403
    assert admin.patch(f"/api/usuarios/{alvo}", json={"perfil": "Analista"}).status_code == 200
    assert padrao.get("/api/eu").json()["perfil"] == "Analista"
    proprio = admin.get("/api/eu").json()["id"]
    assert admin.patch(f"/api/usuarios/{proprio}", json={"perfil": "Padrão"}).status_code == 409


def test_filtros_e_exportacao():
    c = entrar("analista")
    problema = criar(c, "problema", titulo="Raiz")
    criar(c, titulo="=HYPERLINK(1)", crise=True, problema_id=problema["id"])
    criar(c, titulo="Outro caso", estados=["SP"], relatos=[{"texto": "certificado 100% vencido"}])

    def total(**f):
        return c.get("/api/registros/incidente", params=f).json()["total"]

    assert total() == 2 and total(crise=True) == 1 and total(estado="SP") == 1 and total(estado="PB") == 1
    assert total(palavra="CERTIFICADO") == 1 and total(palavra="100%") == 1 and total(palavra="%") == 1
    assert total(problema_id=problema["id"]) == 1 and total(de="2099-01-01") == 0 and total(ate="2000-01-01") == 0
    csv = c.get("/api/registros/incidente/exportar", params={"crise": True}).content.decode("utf-8")
    assert csv.startswith("\ufeffID;") and "'=HYPERLINK(1)" in csv and "Outro caso" not in csv


def test_indicadores_e_relatorio():
    c = entrar("analista")
    a = criar(c)
    criar(c, crise=True, prioridade="Baixo", origem="Externo")
    c.post(f"/api/registro/{a['id']}/fechar", json=fechamento())
    d = c.get("/api/indicadores").json()
    i = d["incidente"]
    assert (i["total"], i["ativos"], i["crises"], i["crises_ativas"]) == (2, 1, 1, 1)
    assert i["tempo_medio_horas"] == 6 and i["aging_horas"] == 10
    assert i["por_produto"] == [{"nome": "Aula Prática", "valor": 2}]
    assert sum(m["incidentes"] for m in d["evolucao_mensal"]) == 2
    assert d["problema"]["total"] == 0
    assert len(c.get("/api/relatorios/incidente").json()) == 1


def test_excluir_problema_desvincula_incidente():
    c = entrar("admin")
    p = criar(c, "problema")
    i = criar(c, problema_id=p["id"])
    assert c.delete(f"/api/registro/{p['id']}").status_code == 204
    assert c.get(f"/api/registro/{i['id']}").json()["problema"] is None


def test_imagens():
    c, outro = entrar("padrao"), entrar("outro")
    assert c.post("/api/imagens", files={"arquivo": ("a.png", b"<svg onload=alert(1)>")}).status_code == 415
    assert c.post("/api/imagens", files={"arquivo": ("a.png", PNG + b"0" * 5 * 1024 * 1024)}).status_code == 413
    imagem = c.post("/api/imagens", files={"arquivo": ("a.png", PNG)}).json()["id"]
    assert outro.post("/api/registros/incidente", json=corpo(relatos=[{"imagem_id": imagem}])).status_code == 422
    criar(c, relatos=[{"texto": "Veja"}, {"imagem_id": imagem}])
    assert outro.get(f"/api/imagens/{imagem}").content == PNG


def _ativar_azure(admin):
    r = admin.put("/api/equipes/Infraestrutura", json={
        "azure_ativo": True, "azure_projeto": "Meu Projeto", "azure_area": "Projeto\\Infra", "azure_tipos": "incidente",
    })
    assert r.status_code == 200


def test_azure_cria_bug_conforme_regra(monkeypatch):
    chamadas = []

    def falso(url, **kw):
        chamadas.append((url, kw))
        return httpx.Response(200, json={"id": 77, "_links": {"html": {"href": "https://dev.azure.com/x/77"}}})

    monkeypatch.setattr(azure.httpx, "post", falso)
    c = entrar("admin")
    assert c.get(f"/api/registro/{criar(c)['id']}").json()["azure"]["status"] is None and not chamadas
    _ativar_azure(c)
    r = c.get(f"/api/registro/{criar(c, titulo='<b>x</b>', relatos=[{'texto': '<script>'}])['id']}").json()
    assert r["azure"] == {"status": "criado", "id": 77, "url": "https://dev.azure.com/x/77", "erro": None}
    url, kw = chamadas[0]
    assert url == "https://dev.azure.com/org/Meu%20Projeto/_apis/wit/workitems/$Bug"
    campos = {x["path"]: x["value"] for x in kw["json"]}
    assert campos["/fields/System.AreaPath"] == "Projeto\\Infra"
    assert campos["/fields/Microsoft.VSTS.Common.Priority"] == 2
    assert "<script>" not in campos["/fields/Microsoft.VSTS.TCM.ReproSteps"]
    criar(c, "problema")
    criar(c, time_atuacao="Produto")
    assert len(chamadas) == 1
    assert c.post(f"/api/registro/{r['id']}/azure").status_code == 409


def test_azure_falha_e_nova_tentativa(monkeypatch):
    respostas = [httpx.Response(203, text="login"), httpx.Response(200, json={"id": 5})]
    monkeypatch.setattr(azure.httpx, "post", lambda *a, **k: respostas.pop(0))
    c = entrar("admin")
    _ativar_azure(c)
    r = criar(c)
    erro = c.get(f"/api/registro/{r['id']}").json()["azure"]
    assert erro["status"] == "erro" and "203" in erro["erro"]
    assert c.post(f"/api/registro/{r['id']}/azure").status_code == 202
    assert c.get(f"/api/registro/{r['id']}").json()["azure"]["id"] == 5


def test_email(monkeypatch):
    c = entrar("admin")
    r = criar(c)
    assert c.post(f"/api/registro/{r['id']}/notificar").status_code == 503
    enviados = []

    class Smtp:
        def __init__(self, *a, **k): ...
        def __enter__(self): return self
        def __exit__(self, *a): ...
        def send_message(self, m): enviados.append(m)

    monkeypatch.setattr(config(), "smtp_host", "smtp.teste")
    monkeypatch.setattr(config(), "smtp_remetente", "app@exemplo.com")
    monkeypatch.setattr(correio.smtplib, "SMTP", Smtp)
    assert c.post(f"/api/registro/{r['id']}/notificar").status_code == 503  # equipe sem e-mails
    c.put("/api/equipes/Infraestrutura", json={"emails": "a@exemplo.com, b@exemplo.com"})
    assert c.post(f"/api/registro/{r['id']}/notificar").json()["ultima_notificacao"]
    assert enviados[0]["To"] == "a@exemplo.com, b@exemplo.com"


def test_login_google(monkeypatch):
    info = {"email": "Nova@Exemplo.com", "email_verified": True, "name": "Nova"}
    monkeypatch.setattr(acesso.id_token, "verify_oauth2_token", lambda *a: info)
    c = TestClient(app)

    def login():
        return c.post("/api/acesso/google", json={"credencial": "t"})

    assert login().json() | {"id": 0} == {"id": 0, "email": "nova@exemplo.com", "nome": "Nova", "perfil": "Padrão"}
    info["email"] = "alguem@fora.com"
    assert login().status_code == 403
    info["email"] = "chefe@fora.com"
    assert login().json()["perfil"] == "Administrador"
    info["email_verified"] = False
    assert login().status_code == 403
    monkeypatch.undo()
    assert login().status_code == 401  # token inválido de verdade


def test_producao_recusa_configuracao_insegura():
    base = {"_env_file": None, "ambiente": "producao", "dominios_permitidos": "exemplo.com"}
    with pytest.raises(ValueError):
        Config(**base, login_demo=True, segredo_sessao="x" * 40)
    with pytest.raises(ValueError):
        Config(**base, login_demo=False, segredo_sessao="curto")
