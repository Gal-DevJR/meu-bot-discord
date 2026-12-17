# ============================================================
# TEXTOS DO BOT
#
# Aqui você edita só as FRASES. Regras para não quebrar o bot:
#   - mantenha as aspas "..." em volta de cada texto
#   - na lista REGRAS, mantenha os parênteses e a vírgula no fim de cada item
#   - não escreva aspas duplas (") dentro de um texto
#   - {servidor} e {usuario} são preenchidos pelo bot: não apague
# ============================================================

# Título principal da mensagem de regras
TITULO = "POLÍTICA DE CONDUTA E CONVIVÊNCIA | AZOV"

BEM_VINDO = "Bem-vindo ao **{servidor}**! 🪖"

INTRO = """
Seja bem-vindo ao AZOV!

Para manter um ambiente organizado, respeitoso e agradável para todos, é importante que cada membro conheça e siga as regras da comunidade.

Leia as orientações com atenção e procure respeitá-las durante sua participação. Elas existem para garantir uma boa convivência entre os membros e manter o bom funcionamento da nossa comunidade.

Em caso de dúvidas, entre em contato com a administração.
"""

# Onde denunciar (usado na regra 11). Quando criar o canal, troque por algo como:
# ONDE_DENUNCIAR = "no canal <#ID_DO_CANAL>"
ONDE_DENUNCIAR = "pelos canais oficiais"

# Cada regra é (título, texto). O símbolo de número (❶ ❷ ❸...) é colocado
# automaticamente pelo bot, na ordem em que as regras aparecem aqui.
REGRAS = [
    (
        "Respeito",
        "Todos os integrantes devem ser tratados com cordialidade e seriedade. Não serão toleradas ofensas, provocações deliberadas ou discussões agressivas, devendo eventuais conflitos pessoais ser resolvidos fora da comunidade.",
    ),
    (
        "Combate ao preconceito",
        "São vedados o racismo, a homofobia, o machismo e a xenofobia, inclusive contra russos, ucranianos ou qualquer outra nacionalidade, sendo tais condutas passíveis de remoção imediata.",
    ),
    (
        "Assédio e difamação",
        "O assédio, a perseguição, a calúnia e a difamação são vedados e sujeitam o infrator à remoção imediata.",
    ),
    (
        "Símbolos e identidade visual",
        "Nomes, avatares, banners e demais elementos visuais não poderão conter ofensas, discriminação, conteúdo sexual ou provocações, tampouco símbolos, saudações ou imagens nazistas, fascistas ou extremistas, ainda que em tom de brincadeira. A Administração poderá exigir a alteração de qualquer elemento em desacordo com esta regra.",
    ),
    (
        "Ausência de vínculo com a realidade",
        "A AZOV é uma comunidade recreativa de simulação militar. Patentes, unidades e operações existem exclusivamente no âmbito do jogo e não representam governo, força armada, partido ou movimento político. Em razão disso, não é permitido debater política ou conflitos reais, sendo igualmente vedadas a apologia a crimes de guerra e o deboche de vítimas.",
    ),
    (
        "Hierarquia e comunicação",
        "Os integrantes devem observar a hierarquia e as orientações do responsável pela atividade. Eventuais discordâncias deverão ser apresentadas de forma reservada, por meio dos canais da Administração, e nunca durante uma operação. A comunicação deve ser objetiva e compatível com a atividade em curso.",
    ),
    (
        "Identificação",
        "Os integrantes devem utilizar no Discord o mesmo nome empregado no jogo, ou apelido reconhecido pela equipe, a fim de facilitar a identificação mútua. Não é exigido o uso do nome real.",
    ),
    (
        "Presença nos canais de voz",
        "Sempre que estiverem jogando Arma Reforger, todos os integrantes devem permanecer conectados a um canal de voz do Discord. A medida permite que os demais membros identifiquem quem está online e possam se juntar à partida. Não é obrigatório falar ou utilizar o microfone; basta permanecer na call enquanto estiver jogando.",
    ),
    (
        "Spam e flood",
        "São vedados o spam, a repetição de mensagens (flood) e o uso excessivo de comandos.",
    ),
    (
        "Divulgação",
        "A divulgação de links, convites e comunidades externas depende de autorização prévia da Administração.",
    ),
    (
        "Conteúdo proibido",
        "É proibido o compartilhamento de conteúdo pornográfico ou sexualmente explícito, de violência gráfica (gore) e de materiais ilícitos ou abusivos.",
    ),
    (
        "Denúncias e sanções",
        f"As infrações devem ser comunicadas à Administração {ONDE_DENUNCIAR}, acompanhadas de evidência (clipe ou captura de tela). Conforme a natureza, a gravidade e a reincidência da conduta, poderão ser aplicadas as medidas de orientação, advertência, restrição temporária, suspensão, remoção de função, expulsão ou banimento. A permanência na comunidade implica ciência e aceitação destas regras e de suas eventuais atualizações.",
    ),
]

# Nota pequena no rodapé da mensagem (sem negrito, o rodapé não aceita)
NOTA = "ⓘ Nota: esta comunidade é independente e não possui nenhum vínculo, oficial ou extraoficial, com a força militar real de mesmo nome, com seus integrantes ou com qualquer instituição."

# Símbolos de numeração (❶ até ⓴). Passando de 20 regras, o bot usa "21.", "22."...
NUMEROS = ["❶", "❷", "❸", "❹", "❺", "❻", "❼", "❽", "❾", "❿",
           "⓫", "⓬", "⓭", "⓮", "⓯", "⓰", "⓱", "⓲", "⓳", "⓴"]

RESPOSTA_OI = "Fala, {usuario}!"

BOAS_VINDAS_TITULO = "Bem-vindo ao AZOV"

LORE = """
A Brigada de Assalto AZOV surgiu em 2026, na Ucrânia, por iniciativa de um pequeno grupo de veteranos militares. A proposta era estabelecer uma Companhia Militar Privada de amplo espectro de atuação, voltada à prestação de serviços especializados em operações especiais e missões de alto valor.

A companhia foi concebida para reunir profissionais de diferentes especialidades sob uma única estrutura, permitindo atender a diferentes demandas operacionais.

Atualmente, a AZOV possui um campo de atuação diversificado, abrangendo diferentes modalidades de operações militares especializadas. Entre suas áreas de atuação estão operações de assalto, reconhecimento, ações aeromóveis, operações antitanque e outras atividades de caráter especializado.

Essa diversidade reflete a proposta original da companhia: reunir diferentes especialidades e capacidades operacionais sob uma mesma organização, permitindo sua atuação em missões de naturezas distintas.
"""

CONFIRMACAO_DM = (
    "**ALISTAMENTO ENVIADO**\n\n"
    "Sua ficha foi enviada com sucesso e está aguardando análise da equipe.\n\n"
    "Assim que houver uma atualização, você será informado por aqui.\n\n"
    "Agradecemos pela sua inscrição!"
)


# ============================================================
# BOAS-VINDAS E ALISTAMENTO
# ============================================================
BOAS_VINDAS_TITULO = "Bem-vindo ao AZOV"

LORE = """
A Brigada de Assalto AZOV surgiu em 2026, na Ucrânia, por iniciativa de um pequeno grupo de veteranos militares. A proposta era estabelecer uma Companhia Militar Privada de amplo espectro de atuação, voltada à prestação de serviços especializados em operações especiais e missões de alto valor.

A companhia foi concebida para reunir profissionais de diferentes especialidades sob uma única estrutura, permitindo atender a diferentes demandas operacionais.

Atualmente, a AZOV possui um campo de atuação diversificado, abrangendo diferentes modalidades de operações militares especializadas. Entre suas áreas de atuação estão operações de assalto, reconhecimento, ações aeromóveis, operações antitanque e outras atividades de caráter especializado.

Essa diversidade reflete a proposta original da companhia: reunir diferentes especialidades e capacidades operacionais sob uma mesma organização, permitindo sua atuação em missões de naturezas distintas.
"""

CONFIRMACAO_DM = (
    "**ALISTAMENTO ENVIADO**\n\n"
    "Sua ficha foi enviada com sucesso e está aguardando análise da equipe.\n\n"
    "Assim que houver uma atualização, você será informado por aqui.\n\n"
    "Agradecemos pela sua inscrição!"
)

MSG_APROVADO = (
    "**ALISTAMENTO APROVADO**\n\n"
    "Sua ficha foi analisada e aprovada. Você agora faz parte do AZOV.\n\n"
    "Recomendamos que comece conhecendo os canais da comunidade, leia as orientações "
    "iniciais e familiarize-se com a organização dos esquadrões.\n\n"
    "A partir daqui, conte com a equipe para ajudar nos seus primeiros passos.\n\n"
    "**Seja bem-vindo ao AZOV!**"
)

MSG_REPROVADO = (
    "**ALISTAMENTO NÃO APROVADO**\n\n"
    "Após a análise, informamos que sua ficha de alistamento não foi aprovada neste momento.\n\n"
    "Caso tenha dúvidas sobre a decisão, entre em contato com a administração para obter "
    "esclarecimentos.\n\n"
    "Agradecemos pelo interesse em fazer parte do AZOV e desejamos boa sorte em suas "
    "próximas oportunidades."
)
