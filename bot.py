import os
from threading import Thread
from flask import Flask
import discord
from discord.ext import commands

# ===== CONFIGURAÇÃO (troque pelos seus valores) =====
ID_CANAL_REGRAS = 1580084273992699976      # ID do canal de regras (só números)
BANNER_ARQUIVO = "imagens/banner.png"     # caminho da imagem dentro do repositório ("" = sem banner)
COR_EMBED = discord.Color.from_rgb(85, 107, 47)

INTRO = "Para a convivência ser boa para todos, siga as regras abaixo:"
REGRAS = [
    "**1. Respeito acima de tudo.** Sem ofensa, assédio ou discurso de ódio.",
    "**2. Ficção é ficção.** A guerra do jogo é jogo. Sem apologia a crimes de guerra reais, sem zoar vítimas e sem ódio por nacionalidade.",
    "**3. Sem spam, flood ou divulgação** sem permissão.",
    "**4. Jogo limpo.** Sem cheat ou exploit nos servidores do clã.",
    "**5. Siga a staff.** Discordou? Fale no privado, não no chat.",
]
RODAPE = "O descumprimento das regras pode gerar aviso, mute ou banimento."
# =====================================================

PASTA_BOT = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot está online!"

def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def manter_online():
    Thread(target=run, daemon=True).start()

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

regras_ok = False

def caminho_banner():
    """Devolve o caminho do banner se o arquivo existir, senão None."""
    if not BANNER_ARQUIVO:
        return None
    caminho = os.path.join(PASTA_BOT, BANNER_ARQUIVO)
    return caminho if os.path.isfile(caminho) else None

def montar_embeds(guild, tem_banner):
    embeds = []
    if tem_banner:
        banner = discord.Embed(color=COR_EMBED)
        banner.set_image(url="attachment://banner.png")
        embeds.append(banner)
    texto = (
        f"Bem-vindo ao **{guild.name}**! 🪖\n\n"
        f"{INTRO}\n\n"
        + "\n\n".join(f"➤ {r}" for r in REGRAS)
    )
    corpo = discord.Embed(description=texto, color=COR_EMBED)
    corpo.set_footer(text=RODAPE)
    embeds.append(corpo)
    return embeds

@bot.event
async def on_ready():
    global regras_ok
    print(f"Bot ligado como: {bot.user}")
    if regras_ok:
        return

    canal = bot.get_channel(ID_CANAL_REGRAS)
    if canal is None:
        print("Canal de regras não encontrado. Confira o ID_CANAL_REGRAS.")
        return

    caminho = caminho_banner()
    if BANNER_ARQUIVO and caminho is None:
        print(f"Banner não encontrado em '{BANNER_ARQUIVO}'. Confira se o arquivo está no repositório com esse nome.")

    embeds = montar_embeds(canal.guild, caminho is not None)

    def arquivos():
        # o arquivo só pode ser usado uma vez, então criamos um novo a cada envio
        return [discord.File(caminho, filename="banner.png")] if caminho else []

    try:
        msg = None
        async for m in canal.history(limit=100):
            if m.author == bot.user and m.embeds:
                msg = m
                break

        if msg:
            await msg.edit(embeds=embeds, attachments=arquivos())
        else:
            await canal.send(embeds=embeds, files=arquivos())
    except discord.Forbidden:
        print("Sem permissão no canal de regras (Ver Canal, Enviar Mensagens, Inserir Links, Anexar Arquivos, Ler Histórico de Mensagens).")
        return

    regras_ok = True

@bot.command()
async def oi(ctx):
    await ctx.send(f"Fala, {ctx.author.mention}!")

token = os.environ.get("TOKEN")
if not token:
    raise SystemExit("Variável TOKEN não encontrada.")

manter_online()
bot.run(token)
