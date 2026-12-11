import json
import os
import secrets
import urllib.parse
import urllib.request
from threading import Thread

import discord
from discord.ext import commands
from flask import Flask, redirect, render_template_string, request, session

from textos.mensagens import (
    TITULO, BEM_VINDO, INTRO, REGRAS, NOTA, NUMEROS, RESPOSTA_OI,
    BOAS_VINDAS_TITULO, LORE, CONFIRMACAO_DM,
    MSG_APROVADO, MSG_REPROVADO,
)

# ============================================================
# CONFIGURAÇÃO: o que você troca no dia a dia
# (os textos ficam em textos/mensagens.py)
# IDs: só números. Onde está 0, APAGUE o 0 e cole o ID no lugar
# (nunca cole o ID depois do 0, senão o bot não liga).
# ============================================================
ID_CANAL_REGRAS = 1580084273992699976     # canal de regras
ID_CANAL_BOAS_VINDAS = 1580095543558938654 # canal de boas-vindas (cole o ID no lugar do 0)
ID_CANAL_ALISTAMENTOS = 1580738698100744304  # canal PRIVADO onde chegam as fichas
ID_CARGO_RECRUTA = 1580467761119895593        # cargo Recruta (cole o ID no lugar do 0)
BANNER_ARQUIVO = "imagens/banner.png"    # caminho da imagem no repositório ("" = sem banner)
COR_EMBED = discord.Color(0xFFDD00)      # amarelo #FFDD00
COR_APROVADO = discord.Color(0x2ECC71)   # verde
COR_REPROVADO = discord.Color(0xE74C3C)  # vermelho

# ============================================================
# SERVIDOR WEB: mantém o bot de pé e roda o site de alistamento
# ============================================================
app = Flask(__name__)

# --- login com Discord (os valores vêm das variáveis do Render) ---
CLIENT_ID = os.environ.get("DISCORD_CLIENT_ID")
CLIENT_SECRET = os.environ.get("DISCORD_CLIENT_SECRET")
SITE_URL = (os.environ.get("SITE_URL") or "").rstrip("/")
REDIRECT_URI = f"{SITE_URL}/callback"
LOGIN_CONFIGURADO = all(
    [CLIENT_ID, CLIENT_SECRET, SITE_URL, os.environ.get("SECRET_KEY")]
)

app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_SECURE=SITE_URL.startswith("https://"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

if not LOGIN_CONFIGURADO:
    print(
        "Login do site desativado: faltam variáveis no Render "
        "(DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET, SECRET_KEY, SITE_URL)."
    )

PAGINA = """
<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alistamento AZOV</title>
<style>
  body { margin:0; min-height:100vh; display:flex; align-items:center;
         justify-content:center; background:#0d0d0f; color:#eee;
         font-family: system-ui, sans-serif; }
  .caixa { max-width:420px; width:90%; padding:32px; background:#16161a;
           border:1px solid #333; border-top:4px solid #FFDD00;
           border-radius:10px; text-align:center; }
  h1 { color:#FFDD00; margin-top:0; }
  .botao { display:inline-block; margin-top:16px; padding:12px 24px;
           background:#FFDD00; color:#111; font-weight:700;
           text-decoration:none; border-radius:8px; }
  .sec { color:#999; font-size:14px; }
</style>
</head>
<body>
  <div class="caixa">
    <h1>Alistamento AZOV</h1>
    {% if usuario %}
      <p>Você entrou como <strong>{{ usuario.nome }}</strong>.</p>
      <p class="sec">Login funcionando! O formulário vem na próxima etapa.</p>
      <a class="sec" href="/logout">Sair</a>
    {% else %}
      <p>Para se alistar, confirme quem você é com sua conta do Discord.</p>
      <a class="botao" href="/login">Entrar com o Discord</a>
      {% if erro %}<p class="sec">{{ erro }}</p>{% endif %}
    {% endif %}
  </div>
</body>
</html>
"""


def chamar_discord(url, dados=None, token=None):
    """Faz uma chamada simples à API do Discord e devolve a resposta em JSON."""
    cabecalhos = {"User-Agent": "AzovBot (site de alistamento, 1.0)"}
    corpo = None
    if dados is not None:
        corpo = urllib.parse.urlencode(dados).encode()
        cabecalhos["Content-Type"] = "application/x-www-form-urlencoded"
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    pedido = urllib.request.Request(url, data=corpo, headers=cabecalhos)
    with urllib.request.urlopen(pedido, timeout=10) as resposta:
        return json.loads(resposta.read().decode())


@app.route("/")
def home():
    # esta página é usada pelo monitor de ping: não mexa
    return "Bot está online!"


@app.route("/alistamento")
def alistamento():
    return render_template_string(
        PAGINA,
        usuario=session.get("usuario"),
        erro=session.pop("erro", None),
    )


@app.route("/login")
def login():
    if not LOGIN_CONFIGURADO:
        session["erro"] = "Login indisponível no momento. Avise a staff."
        return redirect("/alistamento")
    estado = secrets.token_urlsafe(16)
    session["estado_oauth"] = estado
    parametros = urllib.parse.urlencode({
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": "identify",
        "state": estado,
    })
    return redirect(f"https://discord.com/oauth2/authorize?{parametros}")


@app.route("/callback")
def callback():
    esperado = session.pop("estado_oauth", None)
    if request.args.get("error") or not esperado or request.args.get("state") != esperado:
        session["erro"] = "Login cancelado ou expirado. Tente de novo."
        return redirect("/alistamento")

    try:
        token = chamar_discord(
            "https://discord.com/api/oauth2/token",
            dados={
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": request.args.get("code", ""),
                "redirect_uri": REDIRECT_URI,
            },
        )["access_token"]
        usuario = chamar_discord("https://discord.com/api/users/@me", token=token)
    except Exception as erro:
        print(f"Erro no login com Discord: {erro}")
        session["erro"] = "Não consegui confirmar sua conta. Tente de novo."
        return redirect("/alistamento")

    session["usuario"] = {
        "id": str(usuario["id"]),
        "nome": usuario.get("global_name") or usuario["username"],
    }
    return redirect("/alistamento")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/alistamento")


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
# APROVAR / REPROVAR (botões que ficam na ficha)
# ============================================================
async def decidir(interaction: discord.Interaction, aprovado: bool):
    # só quem tem "Gerenciar Cargos" pode decidir
    if not interaction.user.guild_permissions.manage_roles:
        await interaction.response.send_message(
            "Só a staff pode decidir alistamentos.", ephemeral=True
        )
        return

    # avisa o Discord que estamos trabalhando (evita erro de "demorou demais")
    await interaction.response.defer()

    ficha = interaction.message.embeds[0]

    # o ID do candidato fica guardado no rodapé da ficha
    try:
        id_candidato = int(ficha.footer.text.split(":")[1].strip())
    except (AttributeError, IndexError, ValueError):
        await interaction.followup.send(
            "❌ Não consegui identificar o candidato nesta ficha.", ephemeral=True
        )
        return

    try:
        membro = await interaction.guild.fetch_member(id_candidato)
    except discord.NotFound:
        await interaction.followup.send(
            "❌ Essa pessoa não está mais no servidor.", ephemeral=True
        )
        return

    # se aprovado, entrega o cargo ANTES de mudar a ficha
    if aprovado:
        cargo = interaction.guild.get_role(ID_CARGO_RECRUTA)
        if cargo is None:
            await interaction.followup.send(
                "❌ Cargo Recruta não encontrado. Confira o ID_CARGO_RECRUTA.",
                ephemeral=True,
            )
            return
        try:
            await membro.add_roles(cargo, reason="Alistamento aprovado")
        except discord.Forbidden:
            await interaction.followup.send(
                "❌ Não consegui dar o cargo. Coloque o cargo do bot ACIMA do cargo "
                "Recruta na lista de cargos e confira se ele tem 'Gerenciar Cargos'.",
                ephemeral=True,
            )
            return

    # avisa o candidato por mensagem privada
    texto = MSG_APROVADO if aprovado else MSG_REPROVADO
    try:
        await membro.send(texto)
        dm_ok = True
    except discord.Forbidden:
        dm_ok = False

    # atualiza a ficha: cor nova, decisão registrada e botões removidos
    nova = ficha.copy()
    nova.color = COR_APROVADO if aprovado else COR_REPROVADO
    status = "✅ Aprovado" if aprovado else "❌ Reprovado"
    nova.add_field(
        name="Decisão",
        value=f"{status} por {interaction.user.mention}",
        inline=False,
    )
    await interaction.edit_original_response(embed=nova, view=None)

    if not dm_ok:
        await interaction.followup.send(
            "Decisão registrada, mas não consegui avisar o candidato "
            "(as DMs dele estão fechadas).",
            ephemeral=True,
        )


class BotoesDecisao(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # os botões nunca expiram

    @discord.ui.button(label="Aprovar", style=discord.ButtonStyle.success,
                       emoji="✅", custom_id="azov_aprovar")
    async def aprovar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await decidir(interaction, aprovado=True)

    @discord.ui.button(label="Reprovar", style=discord.ButtonStyle.danger,
                       emoji="❌", custom_id="azov_reprovar")
    async def reprovar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await decidir(interaction, aprovado=False)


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
        # o bot lê este ID quando alguém clica em Aprovar/Reprovar (não apague)
        ficha.set_footer(text=f"ID do candidato: {interaction.user.id}")

        try:
            await canal.send(embed=ficha, view=BotoesDecisao())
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
        super().__init__(timeout=None)  # os botões nunca expiram
        # botão que leva ao site de alistamento (só aparece se SITE_URL estiver configurado)
        if SITE_URL:
            self.add_item(discord.ui.Button(
                label="Alistar-se pelo site",
                style=discord.ButtonStyle.link,
                url=f"{SITE_URL}/alistamento",
                emoji="🌐",
            ))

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
    # faz os botões continuarem funcionando depois que o bot reinicia
    bot.add_view(BotaoAlistamento())
    bot.add_view(BotoesDecisao())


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
