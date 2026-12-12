"""Flask application factory."""

from __future__ import annotations

from flask import Flask

from azov.config import Settings
from azov.web.routes import register_routes


def create_web_app(bot, settings: Settings) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(settings.project_dir / "templates"),
    )
    app.secret_key = settings.flask_secret_key
    app.config.update(
        SESSION_COOKIE_SECURE=settings.site_url.startswith("https://"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=32 * 1024,
    )

    if not settings.login_configured:
        app.logger.warning(
            "Login OAuth2 desativado: configure DISCORD_CLIENT_ID, "
            "DISCORD_CLIENT_SECRET, SECRET_KEY e SITE_URL."
        )

    register_routes(app, bot, settings)
    return app
