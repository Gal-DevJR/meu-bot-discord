import os
from threading import Thread
from flask import Flask
import discord
from discord.ext import commands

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

@bot.event
async def on_ready():
    print(f"Bot ligado como: {bot.user}")

@bot.command()
async def oi(ctx):
    await ctx.send(f"Fala, {ctx.author.mention}!")

token = os.environ.get("TOKEN")
if not token:
    raise SystemExit("Variável TOKEN não encontrada.")

manter_online()
bot.run(token)
