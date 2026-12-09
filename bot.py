import os
from threading import Thread
from flask import Flask
import discord
from discord.ext import commands

# ===== CONFIGURAÇÃO (troque pelos seus valores) =====
ID_CANAL_REGRAS = 123456789012345678      # ID do canal de regras (só números)
ID_CARGO_VERIFICADO = 123456789012345678  # ID do cargo que libera o servidor
BANNER_URL = ""                           # link permanente da imagem do banner (pode ficar vazio)
COR_EMBED = discord.Color.from_rgb(85, 107, 47)

INTRO = "Para a convivência ser boa para todos, siga as regras abaixo:"
REGRAS = [
    "**1. Respeito acima de tudo.** Sem ofensa, assédio ou discurso de ódio.",
    "**2. Ficção é ficção.** A guerra do jogo é jogo. Sem apologia a crimes de guerra reais, sem zoar vítimas e sem ódio por nacionalidade.",
    "**3. Sem spam, flood ou divulgação** sem permissão.",
    "**4. Jogo limpo.** Sem cheat ou exploit nos servidores do clã.",
    "**5. Siga a staff.** Discordou? Fale no privado, não no chat.",
]
RODAPE_CHAMADA = "**Reaja com ✅ abaixo se concorda com as regras e libere o servidor.**"
# =====================================================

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
msg_regras_id = None

def montar_embeds(guild):
    embeds = []
    if BANNER_URL:
        banner = discord.Embed(color=COR_EMBED)
        banner.set_image(url=BANNER_URL)
        embeds.append(banner)
    texto = (
        f"Bem-vindo ao **{guild.name}**! 🪖\n\n"
        f"{INTRO}\n\n"
        + "\n\n".join(f"➤ {r}" for r in REGRAS)
        + "\n\n▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬\n"
        + RODAPE_CHAMADA
    )
    embeds.append(discord.Embed(description=texto, color=COR_EMBED))
    return embeds

@bot.event
async def on_ready():
    global regras_ok, msg_regras_id
    print(f"Bot ligado como: {bot.user}")
    if regras_ok:
        return

    canal = bot.get_channel(ID_CANAL_REGRAS)
    if canal is None:
        print("Canal de regras não encontrado.")
        return

    embeds = montar_embeds(canal.guild)

    try:
        msg = None
        async for m in canal.history(limit=100):
            if m.author == bot.user and m.embeds:
                msg = m
                break

        if msg:
            await msg.edit(embeds=embeds)
        else:
            msg = await canal.send(embeds=embeds)

        await msg.add_reaction("✅")
    except discord.Forbidden:
        print("Sem permissão no canal de regras (Ver Canal, Enviar Mensagens, Inserir Links, Ler Histórico, Adicionar Reações).")
        return

    msg_regras_id = msg.id
    regras_ok = True

@bot.event
async def on_raw_reaction_add(payload):
    if payload.message_id != msg_regras_id or str(payload.emoji) != "✅":
        return
    if payload.user_id == bot.user.id:
        return

    guild = bot.get_guild(payload.guild_id)
    if guild is None:
        return
    cargo = guild.get_role(ID_CARGO_VERIFICADO)
    if cargo is None:
        print("Cargo verificado não encontrado. Confira o ID_CARGO_VERIFICADO.")
        return

    membro = payload.member
    if membro is None:
        try:
            membro = await guild.fetch_member(payload.user_id)
        except discord.HTTPException:
            print("Membro não encontrado.")
            return
    if membro.bot:
        return

    try:
        await membro.add_roles(cargo)
    except discord.Forbidden:
        print("Sem permissão: o cargo do bot precisa estar ACIMA do cargo verificado e ter Gerenciar Cargos.")

@bot.command()
async def oi(ctx):
    await ctx.send(f"Fala, {ctx.author.mention}!")

token = os.environ.get("TOKEN")
if not token:
    raise SystemExit("Variável TOKEN não encontrada.")

manter_online()
bot.run(token)
