"""HTTP routes for the recruitment site and Discord OAuth2 login."""

from __future__ import annotations

import asyncio
import hmac
import logging
import secrets
import threading
import time
import urllib.parse
from concurrent.futures import TimeoutError as FutureTimeoutError
from http.client import HTTPException as HttpClientError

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


class _Limiter:
    """Limite simples em memória: no máximo `limit` usos por `window` segundos para cada chave."""

    def __init__(self, limit: int, window: float) -> None:
        self.limit = limit
        self.window = window
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str = "global") -> bool:
        now = time.monotonic()
        with self._lock:
            # Descarta registros antigos para a memória não crescer.
            for old_key in [k for k, v in self._hits.items() if not v or now - v[-1] > self.window]:
                del self._hits[old_key]
            hits = [t for t in self._hits.get(key, []) if now - t <= self.window]
            if len(hits) >= self.limit:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            return True

    def release(self, key: str) -> None:
        """Devolve o último uso (quando o envio falhou por erro nosso)."""
        with self._lock:
            if self._hits.get(key):
                self._hits[key].pop()


def _same(first: str, second: str) -> bool:
    """Compare two secrets in constant time, even if they contain non-ASCII characters."""
    return hmac.compare_digest(first.encode("utf-8"), second.encode("utf-8"))


def _back_to_form(error: str):
    session["erro"] = error
    return redirect(url_for("web.alistamento"))


def register_routes(app, bot, settings: Settings) -> None:
    # O blueprint nasce aqui dentro: assim cada app criado tem o seu e o factory pode ser chamado mais de uma vez.
    web = Blueprint("web", __name__)

    # Máx. 30 trocas de login por minuto no site inteiro; 1 envio de ficha por usuário a cada 60 s.
    login_limiter = _Limiter(limit=30, window=60)
    submit_limiter = _Limiter(limit=1, window=60)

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
            or not _same(expected_state, received_state)
        ):
            return _back_to_form("Login cancelado ou expirado. Tente de novo.")

        authorization_code = request.args.get("code", "")
        if not authorization_code:
            return _back_to_form("Não recebi a confirmação do Discord. Tente novamente.")

        if not login_limiter.allow():
            return _back_to_form("Muitas pessoas entrando agora. Tente de novo em 1 minuto.")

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
        except (OSError, HttpClientError, ValueError, KeyError):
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
            "banner_emblema_novo.png",
            mimetype="image/png",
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
            or not _same(expected_csrf, received_csrf)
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

        if not submit_limiter.allow(user["id"]):
            return _back_to_form("Aguarde 1 minuto antes de enviar outra ficha.")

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
            submit_limiter.release(user["id"])
            logger.exception("Tempo limite ao encaminhar um formulário para o Discord.")
            return _back_to_form(
                "Não consegui enviar agora. Tente de novo em instantes."
            )
        except Exception:
            submit_limiter.release(user["id"])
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
        if status == "recruta":
            return _back_to_form("Você já é Recruta. Não precisa se alistar de novo.")
        if status != "ok":
            submit_limiter.release(user["id"])
            return _back_to_form("Não consegui enviar agora. Avise a staff.")

        session["enviado"] = {"dm": dm_sent}
        return redirect(url_for("web.alistamento"))

    app.register_blueprint(web)
