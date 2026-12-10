import os
from threading import Thread

import discord
from discord.ext import commands
from flask import Flask

from textos.mensagens import (
    TITULO, BEM_VINDO, INTRO, REGRAS, NOTA, NUMEROS, RESPOSTA_OI,
)

# ============================================================
# CONFIGURAÇÃO: o que você troca no dia a dia
# (os textos ficam em textos/mensagens.py)
# ============================================================
ID_CANAL_REGRAS = 1580084273992699976    # ID do canal de regras (só números)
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
# BOT
# ============================================================
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

regras_publicadas = False  # evita repetir tudo se o Discord reconectar


@bot.event
async def on_ready():
    global regras_publicadas
    print(f"Bot ligado como: {bot.user}")

    if regras_publicadas:
        return

    canal = bot.get_channel(ID_CANAL_REGRAS)
    if canal is None:
        print("Canal de regras não encontrado. Confira o ID_CANAL_REGRAS.")
        return

    try:
        await publicar_regras(canal)
        regras_publicadas = True
    except discord.Forbidden:
        print("Sem permissão no canal de regras (Ver Canal, Enviar Mensagens, Inserir Links, Anexar Arquivos, Ler Histórico de Mensagens).")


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
