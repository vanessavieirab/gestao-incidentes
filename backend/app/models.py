from datetime import datetime

from sqlalchemy import ForeignKey, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base, DataUTC, agora


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    nome: Mapped[str] = mapped_column(String(200))
    perfil: Mapped[str] = mapped_column(String(20), default="Padrão")
    criado_em: Mapped[datetime] = mapped_column(DataUTC, default=agora)


class Registro(Base):
    """Um incidente ou um problema; os dois têm praticamente os mesmos campos."""

    __tablename__ = "registros"
    __table_args__ = (UniqueConstraint("tipo", "sequencia"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10), index=True)
    sequencia: Mapped[int]
    codigo: Mapped[str] = mapped_column(String(20), index=True)

    titulo: Mapped[str] = mapped_column(String(200))
    prioridade: Mapped[str] = mapped_column(String(10), index=True)
    status: Mapped[str] = mapped_column(String(10), default="Pendente", index=True)
    divisao: Mapped[str] = mapped_column(String(60))
    origem: Mapped[str] = mapped_column(String(20))
    detectado_por: Mapped[str] = mapped_column(String(40))
    time_atuacao: Mapped[str] = mapped_column(String(40))
    crise: Mapped[bool] = mapped_column(default=False)
    thread: Mapped[str] = mapped_column(String(500), default="")
    card_id: Mapped[str] = mapped_column(String(60), default="")
    acoes_imediatas: Mapped[str] = mapped_column(Text, default="")

    inicio: Mapped[datetime] = mapped_column(DataUTC, index=True)
    fim: Mapped[datetime | None] = mapped_column(DataUTC)
    causa: Mapped[str | None] = mapped_column(String(80))
    causa_detalhe: Mapped[str] = mapped_column(String(300), default="")
    conclusao: Mapped[str | None] = mapped_column(String(40))
    solucao_final: Mapped[str] = mapped_column(Text, default="")

    problema_id: Mapped[int | None] = mapped_column(ForeignKey("registros.id", ondelete="SET NULL"))
    aberto_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    encerrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    ultima_notificacao: Mapped[datetime | None] = mapped_column(DataUTC)
    criado_em: Mapped[datetime] = mapped_column(DataUTC, default=agora)

    # Integração: None (não se aplica), "pendente", "criado" ou "erro"
    azure_status: Mapped[str | None] = mapped_column(String(10))
    azure_id: Mapped[int | None]
    azure_url: Mapped[str | None] = mapped_column(String(500))
    azure_erro: Mapped[str | None] = mapped_column(String(300))
    azure_tentativa: Mapped[datetime | None] = mapped_column(DataUTC)

    problema: Mapped["Registro | None"] = relationship(remote_side=[id])
    aberto_por: Mapped[Usuario] = relationship(foreign_keys=[aberto_por_id])
    encerrado_por: Mapped[Usuario | None] = relationship(foreign_keys=[encerrado_por_id])
    marcadores: Mapped[list["Marcador"]] = relationship(cascade="all, delete-orphan", order_by="Marcador.id")
    relatos: Mapped[list["Relato"]] = relationship(cascade="all, delete-orphan", order_by="Relato.id")
    comentarios: Mapped[list["Comentario"]] = relationship(cascade="all, delete-orphan", order_by="Comentario.id")

    def valores(self, grupo: str) -> list[str]:
        return [m.valor for m in self.marcadores if m.grupo == grupo]

    @property
    def duracao_horas(self) -> float | None:
        return round((self.fim - self.inicio).total_seconds() / 3600, 2) if self.fim else None


class Marcador(Base):
    """Campos de múltipla escolha: produto, estado e etapa."""

    __tablename__ = "marcadores"
    __table_args__ = (UniqueConstraint("registro_id", "grupo", "valor"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    registro_id: Mapped[int] = mapped_column(ForeignKey("registros.id", ondelete="CASCADE"))
    grupo: Mapped[str] = mapped_column(String(10))
    valor: Mapped[str] = mapped_column(String(60))


class Imagem(Base):
    __tablename__ = "imagens"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    tipo_mime: Mapped[str] = mapped_column(String(20))
    conteudo: Mapped[bytes] = mapped_column(LargeBinary)
    enviado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(DataUTC, default=agora)


class Relato(Base):
    """Bloco do relato: um texto ou uma imagem."""

    __tablename__ = "relatos"
    id: Mapped[int] = mapped_column(primary_key=True)
    registro_id: Mapped[int] = mapped_column(ForeignKey("registros.id", ondelete="CASCADE"), index=True)
    texto: Mapped[str] = mapped_column(Text, default="")
    imagem_id: Mapped[str | None] = mapped_column(ForeignKey("imagens.id"))


class Comentario(Base):
    __tablename__ = "comentarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    registro_id: Mapped[int] = mapped_column(ForeignKey("registros.id", ondelete="CASCADE"), index=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    texto: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DataUTC, default=agora)
    autor: Mapped[Usuario] = relationship()


class Equipe(Base):
    """Regras de cada time de atuação: Azure DevOps e destinatários de e-mail."""

    __tablename__ = "equipes"
    time: Mapped[str] = mapped_column(String(40), primary_key=True)
    azure_ativo: Mapped[bool] = mapped_column(default=False)
    azure_projeto: Mapped[str] = mapped_column(String(100), default="")
    azure_area: Mapped[str] = mapped_column(String(300), default="")
    azure_tipos: Mapped[str] = mapped_column(String(10), default="ambos")  # incidente, problema ou ambos
    emails: Mapped[str] = mapped_column(String(1000), default="")


class Log(Base):
    __tablename__ = "logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    acao: Mapped[str] = mapped_column(String(60))
    detalhe: Mapped[str] = mapped_column(String(400))
    usuario_email: Mapped[str] = mapped_column(String(254))
    criado_em: Mapped[datetime] = mapped_column(DataUTC, default=agora)
