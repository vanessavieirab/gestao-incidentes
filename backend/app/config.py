from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _lista(valor: str) -> list[str]:
    return [v.strip().lower() for v in valor.split(",") if v.strip()]


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ambiente: str = "desenvolvimento"  # ou "producao"
    database_url: str = "sqlite:///./incidentes.db"
    app_url: str = "http://localhost:3000"
    fuso_horario: str = "America/Sao_Paulo"

    segredo_sessao: str = ""
    sessao_horas: int = 12

    google_client_id: str = ""
    dominios_permitidos: str = ""  # ex.: empresa.com.br
    admin_emails: str = ""
    login_demo: bool = False

    azure_org: str = ""
    azure_pat: str = ""

    smtp_host: str = ""
    smtp_porta: int = 587
    smtp_usuario: str = ""
    smtp_senha: str = ""
    smtp_remetente: str = ""

    @model_validator(mode="after")
    def _validar(self):
        if len(self.segredo_sessao) < 32:
            raise ValueError("Defina SEGREDO_SESSAO com pelo menos 32 caracteres (veja .env.example).")
        if self.producao and self.login_demo:
            raise ValueError("LOGIN_DEMO não pode ser usado em produção.")
        if self.producao and not self.dominios_permitidos and not self.admin_emails:
            raise ValueError("Em produção, defina DOMINIOS_PERMITIDOS ou ADMIN_EMAILS.")
        return self

    @property
    def producao(self) -> bool:
        return self.ambiente == "producao"

    @property
    def dominios(self) -> list[str]:
        return _lista(self.dominios_permitidos)

    @property
    def admins(self) -> list[str]:
        return _lista(self.admin_emails)

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.fuso_horario)


@lru_cache
def config() -> Config:
    return Config()
