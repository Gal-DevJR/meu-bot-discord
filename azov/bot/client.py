"""Discord client setup and lifecycle events."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import discord
from discord.ext import commands

from azov.bot.embeds import publish_rules, publish_welcome
from azov.bot.views import DecisionView, RecruitmentLinkView
from azov.config import (
    ID_CANAL_BOAS_VINDAS,
    ID_CANAL_REGRAS,
    Settings,
)
from textos.mensagens import RESPOSTA_OI

logger = logging.getLogger(__name__)


class AzovBot(commands.Bot):
    def __init__(self, settings: Settings) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

        self.settings = settings
        self._startup_messages_published = False
        self._decision_locks: dict[int, asyncio.Lock] = {}
        self._application_locks: dict[int, asyncio.Lock] = {}

    def get_decision_lock(self, message_id: int) -> asyncio.Lock:
        """Return a per-message lock to prevent simultaneous decisions."""
        return self._decision_locks.setdefault(message_id, asyncio.Lock())

    def get_application_lock(self, candidate_id: int) -> asyncio.Lock:
        """Return a per-candidate lock to prevent duplicate concurrent submissions."""
        return self._application_locks.setdefault(candidate_id, asyncio.Lock())

    async def setup_hook(self) -> None:
        # Persistent views must be registered during setup_hook, before the bot is ready.
        self.add_view(DecisionView())
        logger.info("Views persistentes registradas.")

    async def on_ready(self) -> None:
        bot_user = self.user
        logger.info(
            "Conectado ao Discord como %s (%s).",
            bot_user,
            bot_user.id if bot_user else "?",
        )

        if self._startup_messages_published or bot_user is None:
            return
        self._startup_messages_published = True

        await self._publish_startup_message(
            ID_CANAL_REGRAS,
            lambda channel: publish_rules(channel, bot_user, self.settings),
            "regras",
        )
        await self._publish_startup_message(
            ID_CANAL_BOAS_VINDAS,
            lambda channel: publish_welcome(
                channel,
                bot_user,
                RecruitmentLinkView(self.settings),
                self.settings,
            ),
            "boas-vindas",
        )

    async def _publish_startup_message(
        self,
        channel_id: int,
        publisher: Any,
        label: str,
    ) -> None:
        channel = self.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.fetch_channel(channel_id)
            except discord.HTTPException:
                logger.exception("Canal de %s não encontrado (ID %s).", label, channel_id)
                return

        if not isinstance(channel, discord.TextChannel):
            logger.error("O canal de %s (ID %s) não é um canal de texto.", label, channel_id)
            return

        try:
            await publisher(channel)
        except discord.Forbidden:
            logger.error("Sem permissão para publicar a mensagem de %s.", label)
        except discord.HTTPException:
            logger.exception("Falha ao publicar a mensagem de %s.", label)


def create_bot(settings: Settings) -> AzovBot:
    bot = AzovBot(settings)

    @bot.command(name="oi")
    async def say_hello(ctx: commands.Context[AzovBot]) -> None:
        await ctx.send(RESPOSTA_OI.format(usuario=ctx.author.mention))

    if not settings.has_banner and settings.banner_path is not None:
        logger.warning("Banner não encontrado: %s", settings.banner_path)

    return bot
