import os
from threading import Thread

import discord
from discord.ext import commands
from flask import Flask

from textos.mensagens import (
    TITULO, BEM_VINDO, INTRO, REGRAS, NOTA, NUMEROS, RESPOSTA_OI,
    BOAS_VINDAS_TITULO, LORE, CONFIRMACAO_DM,
)

# ============================================================
# CONFIGURAÇÃO: o que você troca no dia a dia
# (os textos ficam em textos/mensagens.py)
# ============================================================
ID_CANAL_REGRAS = 1580084273992699976    # ID do canal de regras (só números)
ID_CANAL_BOAS_VINDAS = 1580095543558938654   # ID do canal de boas-vindas (troque o 0)
ID_CANAL_ALISTAMENTOS = 01580738698100744304  # ID do canal PRIVADO onde chegam as fichas (troque o 0)
BANNER_ARQUIVO = "imagens/banner.png"   # caminho da imagem no repositório ("" = sem banner)
COR_EMBED = discord.Color(0xFFDD00)     # amarelo #FFDD00 (barra lateral dos embeds)

# ============================================================
# SERVIDOR WEB: serve só para a hospedagem aceitar o bot
# ============================================================
app = Flask(__name__)


@app.route("/")
def home():
    return "Bot está online!"


def manter_online():
    porta = int(os.environ.get("PORT", 8080))
    Thread(target=lambda: app.run(host="0.0.0.0", port=porta), daemon=True).start()


# ============================================================
# BANNER: confere uma vez, ao iniciar, se a imagem existe
# ============================================================
PASTA = os.path.dirname(os.path.abspath(__file__))
CAMINHO_BANNER = os.path.join(PASTA, BANNER_ARQUIVO) if BANNER_ARQUIVO else None
TEM_BANNER = bool(CAMINHO_BANNER and os.path.isfile(CAMINHO_BANNER))

if BANNER_ARQUIVO and not TEM_BANNER:
    print(f"Banner não encontrado em '{BANNER_ARQUIVO}'. Confira o nome e a pasta no repositório.")


def arquivos_do_banner():
    # cada envio precisa de um objeto novo, por isso é uma função
    return [discord.File(CAMINHO_BANNER, filename="banner.png")] if TEM_BANNER else []


# ============================================================
# MENSAGEM DE REGRAS
# ============================================================
def numero(posicao):
    """❶ ❷ ❸... e, passando da lista, '21.', '22.'..."""
    return NUMEROS[posicao] if posicao < len(NUMEROS) else f"{posicao + 1}."


def montar_texto(nome_servidor):
    linhas_regras = [
        f"{numero(i)} **{titulo}.** {texto}"
        for i, (titulo, texto) in enumerate(REGRAS)
    ]
    return (
        f"{BEM_VINDO.format(servidor=nome_servidor)}\n\n"
        f"{INTRO}\n\n"
        + "\n\n".join(linhas_regras)
    )


def montar_embeds(nome_servidor):
    embeds = []

    if TEM_BANNER:
        banner = discord.Embed(color=COR_EMBED)
        banner.set_image(url="attachment://banner.png")
        embeds.append(banner)

    corpo = discord.Embed(
        title=TITULO,
        description=montar_texto(nome_servidor),
        color=COR_EMBED,
    )
    corpo.set_footer(text=NOTA)
    embeds.append(corpo)

    return embeds


async def publicar_regras(canal):
    """Se o bot já postou as regras, edita a mensagem. Senão, posta uma nova."""
    embeds = montar_embeds(canal.guild.name)

    async for msg in canal.history(limit=100):
        if msg.author == bot.user and msg.embeds:
            await msg.edit(embeds=embeds, attachments=arquivos_do_banner())
            return

    await canal.send(embeds=embeds, files=arquivos_do_banner())


# ============================================================
# ALISTAMENTO: formulário (aparece ao clicar no botão)
# ============================================================
class FormularioAlistamento(discord.ui.Modal, title="Alistamento AZOV"):
    nome = discord.ui.TextInput(label="Nome / codinome", max_length=50)
    experiencia = discord.ui.TextInput(
        label="Experiência em Arma Reforger",
        style=discord.TextStyle.paragraph,
        max_length=500,
    )
    horario = discord.ui.TextInput(
        label="Dias e horários em que costuma jogar",
        max_length=200,
    )
    motivo = discord.ui.TextInput(
        label="Por que quer entrar na AZOV?",
        style=discord.TextStyle.paragraph,
        max_length=800,
    )

    async def on_submit(self, interaction: discord.Interaction):
        # avisa o Discord que estamos trabalhando (evita erro de "demorou demais")
        await interaction.response.defer(ephemeral=True)

        canal = bot.get_channel(ID_CANAL_ALISTAMENTOS)
        if canal is None:
            print("Canal de alistamentos não encontrado. Confira o ID_CANAL_ALISTAMENTOS.")
            await interaction.followup.send(
                "❌ Não consegui enviar seu alistamento agora. Avise a staff.",
                ephemeral=True,
            )
            return

        ficha = discord.Embed(title="📋 Novo alistamento", color=COR_EMBED)
        ficha.add_field(
            name="Usuário",
            value=f"{interaction.user.mention} ({interaction.user})",
            inline=False,
        )
        ficha.add_field(name="Nome / codinome", value=self.nome.value, inline=False)
        ficha.add_field(name="Experiência", value=self.experiencia.value, inline=False)
        ficha.add_field(name="Horários", value=self.horario.value, inline=False)
        ficha.add_field(name="Motivo", value=self.motivo.value, inline=False)

        try:
            await canal.send(embed=ficha)
        except discord.Forbidden:
            print("Sem permissão no canal de alistamentos (Ver Canal, Enviar Mensagens, Inserir Links).")
            await interaction.followup.send(
                "❌ Não consegui enviar seu alistamento agora. Avise a staff.",
                ephemeral=True,
            )
            return

        try:
            await interaction.user.send(CONFIRMACAO_DM)
            aviso = "✅ Alistamento enviado! Confirmei também por mensagem privada."
        except discord.Forbidden:
            aviso = (
                "✅ Alistamento enviado! Não consegui te mandar mensagem privada "
                "(suas DMs estão fechadas), então confirmo por aqui."
            )
        await interaction.followup.send(aviso, ephemeral=True)


class BotaoAlistamento(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # o botão nunca expira

    @discord.ui.button(
        label="Alistar-se",
        style=discord.ButtonStyle.success,
        emoji="🎖️",
        custom_id="azov_alistar",
    )
    async def alistar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(FormularioAlistamento())


# ============================================================
# MENSAGEM DE BOAS-VINDAS (lore + botão)
# ============================================================
async def publicar_boas_vindas(canal):
    """Se o bot já postou as boas-vindas, edita a mensagem. Senão, posta uma nova."""
    embed = discord.Embed(
        title=BOAS_VINDAS_TITULO,
        description=LORE,
        color=COR_EMBED,
    )
    embed.set_footer(text=NOTA)

    async for msg in canal.history(limit=100):
        if (msg.author == bot.user and msg.embeds
                and msg.embeds[0].title == BOAS_VINDAS_TITULO):
            await msg.edit(embed=embed, view=BotaoAlistamento())
            return

    await canal.send(embed=embed, view=BotaoAlistamento())


# ============================================================
# BOT
# ============================================================
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

ja_publicou = False  # evita repetir tudo se o Discord reconectar


@bot.event
async def setup_hook():
    # faz o botão continuar funcionando depois que o bot reinicia
    bot.add_view(BotaoAlistamento())


@bot.event
async def on_ready():
    global ja_publicou
    print(f"Bot ligado como: {bot.user}")

    if ja_publicou:
        return
    ja_publicou = True

    # --- regras ---
    canal = bot.get_channel(ID_CANAL_REGRAS)
    if canal is None:
        print("Canal de regras não encontrado. Confira o ID_CANAL_REGRAS.")
    else:
        try:
            await publicar_regras(canal)
        except discord.Forbidden:
            print("Sem permissão no canal de regras (Ver Canal, Enviar Mensagens, Inserir Links, Anexar Arquivos, Ler Histórico de Mensagens).")

    # --- boas-vindas ---
    canal = bot.get_channel(ID_CANAL_BOAS_VINDAS)
    if canal is None:
        print("Canal de boas-vindas não encontrado. Confira o ID_CANAL_BOAS_VINDAS.")
    else:
        try:
            await publicar_boas_vindas(canal)
        except discord.Forbidden:
            print("Sem permissão no canal de boas-vindas (Ver Canal, Enviar Mensagens, Inserir Links, Ler Histórico de Mensagens).")


@bot.command()
async def oi(ctx):
    await ctx.send(RESPOSTA_OI.format(usuario=ctx.author.mention))


# ============================================================
# INÍCIO
# ============================================================
token = os.environ.get("TOKEN")
if not token:
    raise SystemExit("Variável TOKEN não encontrada.")

manter_online()
bot.run(token)
