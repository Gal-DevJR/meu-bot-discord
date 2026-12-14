"""Application settings and logging configuration."""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path


# Discord IDs and visual settings that are normally edited by the server owner.
ID_CANAL_REGRAS = 1580084273992699976
ID_CANAL_BOAS_VINDAS = 1580095543558938654
ID_CANAL_ALISTAMENTOS = 1580738698100744304
ID_CARGO_RECRUTA = 1580467761119895593

BANNER_ARQUIVO = "imagens/banner.png"
BANNER_RECRUTAMENTO_ARQUIVO = "imagens/banner_emblema_novo.png"
COR_EMBED = 0xFFDD00
COR_APROVADO = 0x2ECC71
COR_REPROVADO = 0xE74C3C


@dataclass(frozen=True, slots=True)
class Settings:
    """Immutable settings loaded from environment variables."""

    project_dir: Path
    bot_token: str | None
    discord_client_id: str | None
    discord_client_secret: str | None
    site_url: str
    flask_secret_key: str
    login_secret_configured: bool
    port: int

    @classmethod
    def from_environment(cls) -> "Settings":
        project_dir = Path(__file__).resolve().parent.parent
        secret_key = os.getenv("SECRET_KEY", "").strip()
        site_url = os.getenv("SITE_URL", "").strip().rstrip("/")

        try:
            port = int(os.getenv("PORT", "8080"))
        except ValueError as exc:
            raise ValueError("A variável PORT precisa ser um número inteiro.") from exc

        if not 1 <= port <= 65535:
            raise ValueError("A variável PORT precisa estar entre 1 e 65535.")

        return cls(
            project_dir=project_dir,
            bot_token=os.getenv("TOKEN"),
            discord_client_id=os.getenv("DISCORD_CLIENT_ID"),
            discord_client_secret=os.getenv("DISCORD_CLIENT_SECRET"),
            site_url=site_url,
            flask_secret_key=secret_key or secrets.token_hex(32),
            login_secret_configured=bool(secret_key),
            port=port,
        )

    @property
    def redirect_uri(self) -> str:
        return f"{self.site_url}/callback"

    @property
    def login_configured(self) -> bool:
        return all(
            (
                self.discord_client_id,
                self.discord_client_secret,
                self.site_url,
                self.login_secret_configured,
            )
        )

    @property
    def banner_path(self) -> Path | None:
        if not BANNER_ARQUIVO:
            return None
        return self.project_dir / BANNER_ARQUIVO

    @property
    def has_banner(self) -> bool:
        path = self.banner_path
        return path is not None and path.is_file()

    @property
    def recruitment_banner_path(self) -> Path | None:
        if not BANNER_RECRUTAMENTO_ARQUIVO:
            return None
        return self.project_dir / BANNER_RECRUTAMENTO_ARQUIVO

    @property
    def has_recruitment_banner(self) -> bool:
        path = self.recruitment_banner_path
        return path is not None and path.is_file()


def configure_logging() -> None:
    """Configure one consistent log format for the web app and Discord bot."""
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
