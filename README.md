# AZOV Discord Bot

Bot do Discord e site de alistamento da comunidade AZOV. O projeto mantém o cliente Discord e o servidor web no mesmo processo, com responsabilidades separadas por módulos.

## Requisitos

- Python 3.10 ou superior
- Uma aplicação e um bot criados no Discord Developer Portal
- As variáveis de ambiente listadas em .env.example

## Instalação local

    python -m venv .venv

No Windows:

    .venv\Scripts\activate

No Linux/macOS:

    source .venv/bin/activate

Instale as dependências:

    pip install -r requirements.txt

Configure as variáveis de ambiente usando .env.example como referência. O projeto não carrega arquivos .env automaticamente; configure-as no ambiente de execução.

Inicie os dois serviços com:

    python bot.py

O site usa a porta definida em PORT (8080 por padrão). A rota / responde ao health check do provedor de hospedagem.

## Deploy no Render

- Build command: pip install -r requirements.txt
- Start command: python bot.py
- Configure TOKEN, DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET, SITE_URL e SECRET_KEY nas variáveis de ambiente.
- No Discord Developer Portal, configure a Redirect URI exatamente como SITE_URL/callback.
- Ative o intent Message Content no Developer Portal se quiser manter o comando !oi.

Os IDs dos canais e do cargo Recruta ficam em azov/config.py. O banner das regras é definido por BANNER_ARQUIVO no mesmo arquivo.

## Estrutura

    azov/
    ├── config.py             # IDs, cores e configurações
    ├── bot/
    │   ├── client.py         # cliente Discord e ciclo de vida
    │   ├── embeds.py         # embeds e mensagens recorrentes
    │   ├── services.py       # recebimento de alistamentos
    │   └── views.py          # botões de aprovação e reprovação
    └── web/
        ├── app.py            # criação da aplicação Flask
        ├── discord_api.py    # comunicação OAuth2 com o Discord
        ├── forms.py          # validação dos formulários
        └── routes.py         # rotas do site

    bot.py                    # ponto de entrada
    textos/mensagens.py       # textos editáveis do servidor
    templates/                # página HTML do alistamento
    imagens/                  # banners e imagens

## Testes

    python -m compileall -q azov bot.py textos tests
    python -m unittest discover -s tests -v

## Observações

- O HTML e os arquivos de imagem existentes são mantidos separados da lógica Python.
- As fichas pendentes continuam sendo verificadas no histórico recente do canal de alistamentos (últimas 200 mensagens). Um banco de dados persistente pode ser adicionado posteriormente, quando houver uma solução de armazenamento definida para o ambiente de hospedagem.
- Nunca publique tokens, segredos OAuth2 ou a chave SECRET_KEY no repositório.
