"""Entry point for the AZOV Discord bot and recruitment website."""

from __future__ import annotations

import logging
import threading

from waitress import serve

from azov.bot.client import create_bot
from azov.config import Settings, configure_logging
from azov.web.app import create_web_app

logger = logging.getLogger(__name__)


def main() -> None:
    """Start the web server and the Discord client."""
    settings = Settings.from_environment()
    configure_logging()

    if not settings.bot_token:
        raise SystemExit("A variável de ambiente TOKEN não foi configurada.")

    bot = create_bot(settings)
    web_app = create_web_app(bot, settings)

    web_thread = threading.Thread(
        target=serve,
        kwargs={
            "app": web_app,
            "host": "0.0.0.0",
            "port": settings.port,
            "threads": 4,
        },
        name="azov-web-server",
        daemon=True,
    )
    web_thread.start()
    logger.info("Servidor web iniciado na porta %s.", settings.port)

    bot.run(settings.bot_token, log_handler=None)


if __name__ == "__main__":
    main()
