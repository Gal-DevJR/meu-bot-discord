"""Application submission and Discord-side recruitment workflows."""

from __future__ import annotations

import logging
from typing import TypedDict

import discord
from discord.ext import commands
from discord.utils import escape_markdown, escape_mentions

from azov.config import COR_EMBED, ID_CANAL_ALISTAMENTOS, ID_CARGO_RECRUTA
from azov.bot.views import DecisionView
from textos.mensagens import CONFIRMACAO_DM

logger = logging.getLogger(__name__)


def _safe(text: str) -> str:
    """Neutraliza markdown (links disfarçados) e menções no texto digitado pelo candidato."""
    return escape_mentions(escape_markdown(text))


class ApplicationData(TypedDict):
    nome: str
    idade: str
    esquadrao: str
    mic: str
    experiencia: str
    motivo: str
    disponibilidade: str


async def submit_application(
    bot: commands.Bot,
    candidate_id: int,
    data: ApplicationData,
) -> tuple[str, bool]:
    """Validate membership, prevent duplicate pending applications, and post the form."""
    lock = bot.get_application_lock(candidate_id)  # type: ignore[attr-defined]
    async with lock:
        return await _submit_application(bot, candidate_id, data)


async def _submit_application(
    bot: commands.Bot,
    candidate_id: int,
    data: ApplicationData,
) -> tuple[str, bool]:
    channel = bot.get_channel(ID_CANAL_ALISTAMENTOS)
    if channel is None:
        try:
            channel = await bot.fetch_channel(ID_CANAL_ALISTAMENTOS)
        except discord.HTTPException:
            logger.exception("Não foi possível localizar o canal de alistamentos.")
            return "erro", False

    if not isinstance(channel, discord.TextChannel):
        logger.error("O ID_CANAL_ALISTAMENTOS não aponta para um canal de texto.")
        return "erro", False

    try:
        member = await channel.guild.fetch_member(candidate_id)
    except discord.NotFound:
        return "fora", False
    except discord.HTTPException:
        logger.exception("Falha ao consultar o membro %s no Discord.", candidate_id)
        return "erro", False

    if any(role.id == ID_CARGO_RECRUTA for role in member.roles):
        return "recruta", False

    marker = f"ID do candidato: {candidate_id}"

    try:
        async for message in channel.history(limit=200):
            if message.author.id != bot.user.id or not message.embeds:
                continue

            embed = message.embeds[0]
            if embed.footer.text == marker:
                if not any(field.name == "Decisão" for field in embed.fields):
                    return "pendente", False
    except discord.HTTPException:
        logger.exception("Não foi possível consultar as fichas recentes.")
        return "erro", False

    application_embed = discord.Embed(
        title="📋 Novo alistamento",
        color=discord.Color(COR_EMBED),
    )
    application_embed.add_field(
        name="Usuário", value=f"{member.mention} ({_safe(str(member))})", inline=False
    )
    application_embed.add_field(name="Nome / codinome", value=_safe(data["nome"]), inline=False)
    application_embed.add_field(name="Idade", value=data["idade"], inline=True)
    application_embed.add_field(name="Esquadrão", value=_safe(data["esquadrao"]), inline=True)
    application_embed.add_field(name="Microfone", value=data["mic"], inline=True)
    application_embed.add_field(
        name="Experiência", value=_safe(data["experiencia"]), inline=False
    )
    application_embed.add_field(
        name="Disponibilidade", value=_safe(data["disponibilidade"]), inline=False
    )
    application_embed.add_field(name="Motivo", value=_safe(data["motivo"]), inline=False)
    application_embed.set_footer(text=marker)

    try:
        await channel.send(
            embed=application_embed,
            view=DecisionView(),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except discord.HTTPException:
        logger.exception("Não foi possível publicar a ficha de %s.", candidate_id)
        return "erro", False

    try:
        await member.send(CONFIRMACAO_DM)
        return "ok", True
    except discord.HTTPException:
        logger.info(
            "A ficha foi enviada, mas a DM de confirmação falhou (%s).",
            candidate_id,
        )
        return "ok", False
