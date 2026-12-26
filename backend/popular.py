"""Cria usuários e registros fictícios para demonstração. Uso: python popular.py"""

import random
from datetime import timedelta

from sqlalchemy import func, select

from app import catalogo as c
from app.config import config
from app.db import Base, Sessao, agora, engine
from app.models import Comentario, Marcador, Registro, Relato, Usuario

PESSOAS = [
    ("Ana Demo", "admin@exemplo.com", "Administrador"),
    ("Bruno Demo", "analista@exemplo.com", "Analista"),
    ("Carla Demo", "padrao@exemplo.com", "Padrão"),
] + [(f"Pessoa Fictícia {n:02d}", f"pessoa{n:02d}@exemplo.com", "Padrão") for n in range(1, 12)]

FALHAS = [
    "Lentidão ao abrir a tela de consulta", "Falha 401 na integração de mensagens",
    "Serviço indisponível após atualização", "Fila de processamento travada",
    "Erro ao gerar comprovante", "Sincronização incompleta entre unidades",
    "Tempo esgotado na API de agendamento", "Certificado expirado no ambiente",
    "Captura biométrica não conclui", "Pagamento confirmado sem baixa no sistema",
]


def main() -> None:
    if config().producao:
        raise SystemExit("Os dados de demonstração não podem ser criados em produção.")
    Base.metadata.create_all(engine)
    sorte = random.Random(42)
    with Sessao() as db:
        if db.scalar(select(func.count(Registro.id))):
            raise SystemExit("O banco já tem registros; nada foi alterado.")
        pessoas = []
        for nome, email, perfil in PESSOAS:
            pessoa = db.scalar(select(Usuario).where(Usuario.email == email)) or Usuario(email=email)
            pessoa.nome, pessoa.perfil = nome, perfil
            db.add(pessoa)
            pessoas.append(pessoa)
        db.flush()

        problemas: list[Registro] = []
        for tipo, quantidade in (("problema", 40), ("incidente", 160)):
            inicios = sorted(agora() - timedelta(hours=sorte.uniform(5, 24 * 330)) for _ in range(quantidade))
            for n, inicio in enumerate(inicios, 1):
                divisao = sorte.choice(list(c.DIVISOES))
                produto = sorte.choice(c.DIVISOES[divisao])
                estado = sorte.choice(c.ESTADOS)
                falha = sorte.choice(FALHAS)
                registro = Registro(
                    tipo=tipo, sequencia=n, codigo=f"{inicio.astimezone(config().tz):%y}{n:03d}",
                    titulo=f"[{produto} #{estado}] {falha}",
                    prioridade=sorte.choices(c.PRIORIDADES, [20, 30, 30, 20])[0], divisao=divisao,
                    origem=sorte.choices(c.ORIGENS, [75, 25])[0], detectado_por=sorte.choice(c.DETECTADO_POR),
                    time_atuacao=sorte.choice(c.TIMES), crise=sorte.random() < 0.06,
                    acoes_imediatas="Equipe responsável acionada para análise.",
                    inicio=inicio, criado_em=inicio + timedelta(minutes=sorte.randint(5, 90)),
                    aberto_por=sorte.choice(pessoas),
                    marcadores=[
                        Marcador(grupo="produto", valor=produto), Marcador(grupo="estado", valor=estado),
                        *(Marcador(grupo="etapa", valor=e) for e in sorte.sample(c.ETAPAS, 2)),
                    ],
                    relatos=[Relato(texto=f"{falha}. Registro fictício criado para demonstração do sistema.")],
                )
                if tipo == "incidente" and sorte.random() < 0.2:
                    registro.problema = sorte.choice(problemas)
                if n <= quantidade - 12:
                    escala = 400 if tipo == "problema" else 40
                    registro.fim = min(inicio + timedelta(hours=sorte.expovariate(1 / escala) + 0.5), agora())
                    registro.status = "Resolvido"
                    registro.encerrado_por = sorte.choice(pessoas[:2])
                    registro.causa = sorte.choice(c.CAUSAS[:-1])
                    registro.conclusao = sorte.choice(c.CONCLUSOES[tipo])
                    registro.solucao_final = "Correção aplicada e ambiente validado."
                    registro.comentarios = [Comentario(texto="Ambiente normalizado.", autor=pessoas[1])]
                db.add(registro)
                if tipo == "problema":
                    problemas.append(registro)
        db.commit()
    print("Pronto: 14 usuários, 40 problemas e 160 incidentes fictícios.")


if __name__ == "__main__":
    main()
