"""Flask application factory."""

from __future__ import annotations

from flask import Flask

from azov.config import Settings
from azov.web.routes import register_routes

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "script-src 'self' 'unsafe-inline'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


def create_web_app(bot, settings: Settings) -> Flask:
    app = Flask(
        __name__,
        static_folder=None,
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

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        response.headers.setdefault("Cache-Control", "no-store")
        if settings.site_url.startswith("https://"):
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    register_routes(app, bot, settings)
    return app
