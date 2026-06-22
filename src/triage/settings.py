"""Configurações da aplicação, carregadas de variáveis de ambiente / arquivo .env."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações lidas do ambiente.

    A chave nunca é embutida em código: vem de ANTHROPIC_API_KEY (ou .env).
    Quando ausente, o pipeline cai para o classificador determinístico.
    """

    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-6"
    max_tokens: int = 1024

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def has_api_key(self) -> bool:
        """True se houver chave de API utilizável."""
        return bool(self.anthropic_api_key and self.anthropic_api_key.strip())


def get_settings() -> Settings:
    """Retorna uma instância de Settings (ponto único de configuração)."""
    return Settings()
