"""HTTP routes for the recruitment site and Discord OAuth2 login."""

from __future__ import annotations

import asyncio
import hmac
import logging
import secrets
import urllib.parse
from concurrent.futures import TimeoutError as FutureTimeoutError
from urllib.error import HTTPError, URLError

from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)

from azov.bot.services import submit_application
from azov.config import Settings
from azov.web.discord_api import discord_api_request
from azov.web.forms import parse_application

logger = logging.getLogger(__name__)
web = Blueprint("web", __name__)


def _back_to_form(error: str):
    session["erro"] = error
    return redirect(url_for("web.alistamento"))


def register_routes(app, bot, settings: Settings) -> None:
    @web.get("/")
    def home():
        # Used by the hosting provider's health check.
        return "Bot está online!", 200

    @web.get("/login")
    def login():
        if not settings.login_configured:
            return _back_to_form("Login indisponível no momento. Avise a staff.")

        state = secrets.token_urlsafe(32)
        session["oauth_state"] = state
        session.modified = True

        parameters = urllib.parse.urlencode(
            {
                "client_id": settings.discord_client_id,
                "redirect_uri": settings.redirect_uri,
                "response_type": "code",
                "scope": "identify",
                "state": state,
            }
        )
        return redirect(f"https://discord.com/oauth2/authorize?{parameters}")

    @web.get("/callback")
    def callback():
        expected_state = session.pop("oauth_state", None)
        received_state = request.args.get("state", "")

        if (
            request.args.get("error")
            or not expected_state
            or not hmac.compare_digest(expected_state, received_state)
        ):
            return _back_to_form("Login cancelado ou expirado. Tente de novo.")

        authorization_code = request.args.get("code", "")
        if not authorization_code:
            return _back_to_form("Não recebi a confirmação do Discord. Tente novamente.")

        try:
            token_response = discord_api_request(
                "/oauth2/token",
                form_data={
                    "client_id": settings.discord_client_id or "",
                    "client_secret": settings.discord_client_secret or "",
                    "grant_type": "authorization_code",
                    "code": authorization_code,
                    "redirect_uri": settings.redirect_uri,
                },
            )
            access_token = token_response["access_token"]
            user = discord_api_request("/users/@me", access_token=access_token)
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError):
            logger.exception("Falha durante a autenticação OAuth2 do Discord.")
            return _back_to_form("Não consegui confirmar sua conta. Tente de novo.")

        if "id" not in user or "username" not in user:
            logger.error("A API do Discord retornou dados de usuário incompletos.")
            return _back_to_form("Não consegui confirmar sua conta. Tente de novo.")

        session.clear()
        session["usuario"] = {
            "id": str(user["id"]),
            "nome": user.get("global_name") or user["username"],
        }
        return redirect(url_for("web.alistamento"))

    @web.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("web.alistamento"))

    @web.get("/alistamento")
    def alistamento():
        session.setdefault("csrf", secrets.token_urlsafe(32))
        return render_template(
            "alistamento.html",
            usuario=session.get("usuario"),
            erro=session.pop("erro", None),
            enviado=session.pop("enviado", None),
            csrf=session["csrf"],
        )

    @web.get("/banner/alistamento.png")
    def application_banner():
        return send_from_directory(
            settings.project_dir / "imagens",
            "alistamento.png",
            max_age=86400,
        )

    @web.post("/enviar")
    def send_application():
        user = session.get("usuario")
        if not user:
            return _back_to_form("Entre com o Discord para se alistar.")

        received_csrf = request.form.get("csrf", "")
        expected_csrf = session.get("csrf", "")
        if (
            not expected_csrf
            or not hmac.compare_digest(expected_csrf, received_csrf)
            or request.form.get("site")
        ):
            return _back_to_form(
                "Não foi possível enviar. Atualize a página e tente de novo."
            )

        data, validation_error = parse_application(request.form)
        if validation_error or data is None:
            return _back_to_form(
                validation_error or "Não foi possível validar os dados do formulário."
            )

        if not bot.is_ready() or not bot.loop.is_running():
            return _back_to_form(
                "O sistema ainda está iniciando. Tente novamente em instantes."
            )

        future = None
        try:
            future = asyncio.run_coroutine_threadsafe(
                submit_application(bot, int(user["id"]), data),
                bot.loop,
            )
            status, dm_sent = future.result(timeout=25)
        except FutureTimeoutError:
            if future is not None:
                future.cancel()
            logger.exception("Tempo limite ao encaminhar um formulário para o Discord.")
            return _back_to_form(
                "Não consegui enviar agora. Tente de novo em instantes."
            )
        except (ValueError, RuntimeError):
            logger.exception("Falha ao encaminhar um formulário para o Discord.")
            return _back_to_form(
                "Não consegui enviar agora. Tente de novo em instantes."
            )

        if status == "fora":
            return _back_to_form(
                "Você precisa estar no servidor da Азов para se alistar."
            )
        if status == "pendente":
            return _back_to_form("Você já tem um alistamento em análise.")
        if status != "ok":
            return _back_to_form("Não consegui enviar agora. Avise a staff.")

        session["enviado"] = {"dm": dm_sent}
        return redirect(url_for("web.alistamento"))

    app.register_blueprint(web)
