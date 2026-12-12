"""Small HTTP client for the Discord OAuth2 API."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any


DISCORD_API_BASE = "https://discord.com/api"
USER_AGENT = "AZOVRecruitment/1.0 (+Discord OAuth2)"


def discord_api_request(
    endpoint: str,
    *,
    form_data: dict[str, str] | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """Send a request to Discord and return its JSON response."""
    headers = {"User-Agent": USER_AGENT}
    body = None

    if form_data is not None:
        body = urllib.parse.urlencode(form_data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"

    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    request = urllib.request.Request(
        f"{DISCORD_API_BASE}{endpoint}",
        data=body,
        headers=headers,
        method="POST" if body is not None else "GET",
    )

    with urllib.request.urlopen(request, timeout=10) as response:
        payload = response.read().decode("utf-8")

    result = json.loads(payload)
    if not isinstance(result, dict):
        raise ValueError("A API do Discord retornou uma resposta inesperada.")
    return result
