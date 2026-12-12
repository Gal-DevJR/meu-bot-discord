"""Persistent Discord views for recruitment actions."""

from __future__ import annotations

import logging

import discord

from azov.config import COR_APROVADO, COR_REPROVADO, ID_CARGO_RECRUTA, Settings
from textos.mensagens import MSG_APROVADO, MSG_REPROVADO

logger = logging.getLogger(__name__)


async def process_decision(
    interaction: discord.Interaction,
    *,
    approved: bool,
) -> None:
    if interaction.guild is None or not isinstance(interaction.user, discord.Member):
        await interaction.response.send_message(
            "Esta ação só pode ser realizada dentro do servidor.", ephemeral=True
        )
        return

    if not interaction.user.guild_permissions.manage_roles:
        await interaction.response.send_message(
            "Só a staff pode decidir alistamentos.", ephemeral=True
        )
        return

    message = interaction.message
    if message is None:
        await interaction.response.send_message(
            "Não consegui localizar a ficha deste alistamento.", ephemeral=True
        )
        return

    bot = interaction.client
    lock = bot.get_decision_lock(message.id)  # type: ignore[attr-defined]
    await interaction.response.defer()

    async with lock:
        try:
            latest_message = await message.channel.fetch_message(message.id)
        except discord.HTTPException:
            logger.exception("Não foi possível recarregar a ficha %s.", message.id)
            await interaction.followup.send(
                "Não consegui consultar a ficha. Tente novamente.", ephemeral=True
            )
            return

        if not latest_message.embeds:
            await interaction.followup.send(
                "Não consegui localizar os dados desta ficha.", ephemeral=True
            )
            return

        current_embed = latest_message.embeds[0]
        if any(field.name == "Decisão" for field in current_embed.fields):
            await interaction.followup.send(
                "Esta ficha já recebeu uma decisão.", ephemeral=True
            )
            return

        footer = current_embed.footer.text or ""
        prefix = "ID do candidato: "
        if not footer.startswith(prefix):
            await interaction.followup.send(
                "Não consegui identificar o candidato nesta ficha.", ephemeral=True
            )
            return

        try:
            candidate_id = int(footer.removeprefix(prefix).strip())
        except ValueError:
            await interaction.followup.send(
                "O identificador do candidato nesta ficha é inválido.", ephemeral=True
            )
            return

        try:
            member = await interaction.guild.fetch_member(candidate_id)
        except discord.NotFound:
            await interaction.followup.send(
                "Essa pessoa não está mais no servidor.", ephemeral=True
            )
            return
        except discord.HTTPException:
            logger.exception("Falha ao consultar o candidato %s.", candidate_id)
            await interaction.followup.send(
                "Não consegui consultar o candidato. Tente novamente.", ephemeral=True
            )
            return

        if approved:
            role = interaction.guild.get_role(ID_CARGO_RECRUTA)
            if role is None:
                await interaction.followup.send(
                    "Cargo Recruta não encontrado. Confira ID_CARGO_RECRUTA.",
                    ephemeral=True,
                )
                return

            try:
                await member.add_roles(role, reason="Alistamento aprovado")
            except discord.Forbidden:
                await interaction.followup.send(
                    "Não consegui atribuir o cargo. Verifique se o cargo do bot está "
                    "acima de Recruta e se ele tem a permissão Gerenciar Cargos.",
                    ephemeral=True,
                )
                return
            except discord.HTTPException:
                logger.exception("Falha ao atribuir o cargo Recruta a %s.", candidate_id)
                await interaction.followup.send(
                    "O Discord não aceitou a alteração de cargo. Tente novamente.",
                    ephemeral=True,
                )
                return

        new_embed = current_embed.copy()
        new_embed.color = discord.Color(COR_APROVADO if approved else COR_REPROVADO)
        decision_label = "✅ Aprovado" if approved else "❌ Reprovado"
        new_embed.add_field(
            name="Decisão",
            value=f"{decision_label} por {interaction.user.mention}",
            inline=False,
        )

        try:
            await interaction.edit_original_response(embed=new_embed, view=None)
        except discord.HTTPException:
            logger.exception("Não foi possível atualizar a ficha %s.", message.id)
            await interaction.followup.send(
                "A ação foi processada, mas não consegui atualizar a ficha no canal.",
                ephemeral=True,
            )
            return

        notification = MSG_APROVADO if approved else MSG_REPROVADO
        try:
            await member.send(notification)
        except discord.HTTPException:
            await interaction.followup.send(
                "Decisão registrada, mas não consegui avisar o candidato por mensagem "
                "privada. Verifique as configurações de DM dele.",
                ephemeral=True,
            )


class DecisionView(discord.ui.View):
    """Persistent buttons attached to each application embed."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Aprovar",
        style=discord.ButtonStyle.success,
        emoji="✅",
        custom_id="azov_aprovar",
    )
    async def approve(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        await process_decision(interaction, approved=True)

    @discord.ui.button(
        label="Reprovar",
        style=discord.ButtonStyle.danger,
        emoji="❌",
        custom_id="azov_reprovar",
    )
    async def reject(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:
        await process_decision(interaction, approved=False)


class RecruitmentLinkView(discord.ui.View):
    """A link-only view leading candidates to the recruitment website."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(timeout=None)
        if settings.site_url:
            self.add_item(
                discord.ui.Button(
                    label="Alistar-se pelo site",
                    style=discord.ButtonStyle.link,
                    url=f"{settings.site_url}/alistamento",
                    emoji="🌐",
                )
            )
