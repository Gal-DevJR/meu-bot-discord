"""Discord embeds and recurring server messages."""

from __future__ import annotations

import logging

import discord

from azov.config import COR_EMBED, Settings
from textos.mensagens import (
    BEM_VINDO,
    BOAS_VINDAS_TITULO,
    INTRO,
    LORE,
    NOTA,
    NUMEROS,
    REGRAS,
    TITULO,
)

logger = logging.getLogger(__name__)


def format_rule_number(position: int) -> str:
    if position < len(NUMEROS):
        return NUMEROS[position]
    return f"{position + 1}."


def build_rules_text(server_name: str) -> str:
    rules = [
        f"{format_rule_number(index)} **{title}.** {description}"
        for index, (title, description) in enumerate(REGRAS)
    ]
    return "\n\n".join(
        (BEM_VINDO.format(servidor=server_name), INTRO, *rules)
    )


def build_rules_embeds(server_name: str, settings: Settings) -> list[discord.Embed]:
    embeds: list[discord.Embed] = []

    if settings.has_banner:
        banner_embed = discord.Embed(color=discord.Color(COR_EMBED))
        banner_embed.set_image(url="attachment://banner.png")
        embeds.append(banner_embed)

    content_embed = discord.Embed(
        title=TITULO,
        description=build_rules_text(server_name),
        color=discord.Color(COR_EMBED),
    )
    content_embed.set_footer(text=NOTA)
    embeds.append(content_embed)
    return embeds


def build_welcome_embed(settings: Settings) -> discord.Embed:
    embed = discord.Embed(
        title=BOAS_VINDAS_TITULO,
        description=LORE,
        color=discord.Color(COR_EMBED),
    )
    embed.set_footer(text=NOTA)
    if settings.has_recruitment_banner:
        embed.set_image(url="attachment://banner-emblema-novo.png")
    return embed


def create_recruitment_banner_file(settings: Settings) -> list[discord.File]:
    """Create the recruitment banner attachment for the public welcome message."""
    if not settings.has_recruitment_banner:
        return []

    assert settings.recruitment_banner_path is not None
    return [discord.File(settings.recruitment_banner_path, filename="banner-emblema-novo.png")]


def create_banner_file(settings: Settings) -> list[discord.File]:
    """Create a fresh Discord file object for each message send/edit."""
    if not settings.has_banner:
        return []

    assert settings.banner_path is not None
    return [discord.File(settings.banner_path, filename="banner.png")]


async def publish_rules(
    channel: discord.TextChannel,
    bot_user: discord.ClientUser,
    settings: Settings,
) -> None:
    embeds = build_rules_embeds(channel.guild.name, settings)

    async for message in channel.history(limit=100):
        if (
            message.author.id == bot_user.id
            and any(embed.title == TITULO for embed in message.embeds)
        ):
            await message.edit(embeds=embeds, attachments=create_banner_file(settings))
            logger.info("Mensagem de regras atualizada em #%s.", channel.name)
            return

    await channel.send(embeds=embeds, files=create_banner_file(settings))
    logger.info("Mensagem de regras publicada em #%s.", channel.name)


async def publish_welcome(
    channel: discord.TextChannel,
    bot_user: discord.ClientUser,
    recruitment_view: discord.ui.View,
    settings: Settings,
) -> None:
    embed = build_welcome_embed(settings)

    async for message in channel.history(limit=100):
        if (
            message.author.id == bot_user.id
            and any(item.title == BOAS_VINDAS_TITULO for item in message.embeds)
        ):
            await message.edit(embed=embed, view=recruitment_view, attachments=create_recruitment_banner_file(settings))
            logger.info("Mensagem de boas-vindas atualizada em #%s.", channel.name)
            return

    await channel.send(embed=embed, view=recruitment_view, files=create_recruitment_banner_file(settings))
    logger.info("Mensagem de boas-vindas publicada em #%s.", channel.name)
