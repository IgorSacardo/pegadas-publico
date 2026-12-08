"""Configurações da API. Tudo vem de variáveis de ambiente com o prefixo TS_."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Nome do cookie de login. O frontend usa o mesmo nome em src/proxy.ts.
NOME_COOKIE = "ts_acesso"


class Configuracoes(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TS_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # No computador é TS_URL_BANCO. No Render e no Railway a URL chega como DATABASE_URL.
    url_banco: str = Field(validation_alias=AliasChoices("TS_URL_BANCO", "DATABASE_URL"))
    ambiente: Literal["desenvolvimento", "teste", "producao"] = "desenvolvimento"
    horas_validade_login: int = Field(12, ge=1, le=72)
    # O cookie só anda em HTTPS. Desligue apenas para testar em http://localhost.
    cookie_seguro: bool = True

    @field_validator("url_banco")
    @classmethod
    def normalizar_url(cls, valor: str) -> str:
        # O Render e o Railway mandam "postgres://" ou "postgresql://", mas o SQLAlchemy
        # precisa do nome do driver na URL (psycopg 3).
        for prefixo in ("postgres://", "postgresql://"):
            if valor.startswith(prefixo):
                return "postgresql+psycopg://" + valor.removeprefix(prefixo)
        return valor


@lru_cache
def obter_configuracoes() -> Configuracoes:
    return Configuracoes()  # type: ignore[call-arg]  # valores vêm do ambiente
