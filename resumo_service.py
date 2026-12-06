"""
Serviço de resumo com IA generativa (TP5).

Carrega um modelo de linguagem pequeno da HuggingFace que roda na CPU
e gera um resumo com insights a partir dos dados do projeto:
clima real (Open-Meteo) + notícias já classificadas pelo modelo de sentimento.
Aqui também fica a montagem do prompt (engenharia de prompt) e do texto final.
"""

import os
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# Qwen2.5 0.5B Instruct: gratuito (licença Apache 2.0), ~1 GB, entende português e roda só na CPU
NOME_MODELO_RESUMO = os.getenv("MODELO_RESUMO", "Qwen/Qwen2.5-0.5B-Instruct")

# Limite de tamanho da resposta. No primeiro teste, com 300, o resumo levou quase 90 s na CPU.
# Esse número é só um teto: o modelo para sozinho quando termina o formato pedido.
# Agora o modelo escreve só a interpretação (temas e recomendações), então o texto é curto.
MAX_TOKENS_RESPOSTA = 200
MAX_TOKENS_POR_FOCO = {"geral": 200, "alertas": 160, "noticias": 160}

# Quantas notícias e quantos dias de alerta entram no prompt e no resumo
MAX_NOTICIAS = 20
MAX_LINHAS_ALERTA = 10

tokenizer = None
modelo = None
erro_carregamento = None

# Papel e regras fixas do modelo (parte "sistema" do prompt)
PROMPT_SISTEMA = (
    "Você é um analista de clima e sustentabilidade que apoia gestores públicos, ONGs e voluntários "
    "no acompanhamento do ODS 13 (Ação Contra a Mudança Global do Clima). "
    "Use somente os dados fornecidos e não invente números nem fatos. "
    "Responda em português do Brasil, de forma curta e direta."
)

# No primeiro teste, com instruções abertas, o modelo escreveu tópicos genéricos sem usar os dados.
# Por isso cada foco traz um modelo de resposta com lacunas <...> para o modelo preencher.
# No teste de 06/12, quando o modelo também escrevia os fatos (datas, cidades e manchetes), ele inventou
# uma cidade que não existe no projeto e copiou manchetes inteiras. Por isso agora o código escreve
# as partes com fatos (veja completar_resumo) e o modelo escreve só a interpretação.
INSTRUCOES_FOCO = {
    "geral": (
        "Escreva só estas duas partes, neste formato. Troque cada <...> por um texto curto, "
        "com suas palavras, sem copiar títulos nem nomes de fontes:\n"
        "NOTÍCIAS\n"
        "- <assunto das notícias marcadas como [Alerta], em até 10 palavras>\n"
        "- <outro assunto importante das notícias, em até 10 palavras>\n"
        "RECOMENDAÇÕES\n"
        "1. <ação prática ligada ao ODS 13 baseada nos dados>\n"
        "2. <outra ação prática ligada ao ODS 13>"
    ),
    "alertas": (
        "Escreva só as ações preventivas, neste formato. Cada <...> deve ser uma frase curta, com suas palavras, "
        "ligada aos riscos e às notícias acima. Não escreva títulos:\n"
        "1. <ação para gestores locais>\n"
        "2. <ação para gestores locais>\n"
        "3. <ação para gestores locais>"
    ),
    "noticias": (
        "Escreva só os 3 temas principais, neste formato. Cada <...> deve citar um assunto concreto das manchetes "
        "(lugar, fato ou número), em até 10 palavras, sem copiar o título inteiro. Não escreva títulos:\n"
        "- <tema 1>\n"
        "- <tema 2>\n"
        "- <tema 3>"
    ),
}


def carregar_modelo():
    """Carrega o modelo de resumo na memória (na primeira vez ele é baixado, ~1 GB)."""
    global tokenizer, modelo, erro_carregamento

    if modelo is not None:
        return True

    try:
        print(f"Carregando o modelo de resumo '{NOME_MODELO_RESUMO}'...")
        tokenizer = AutoTokenizer.from_pretrained(NOME_MODELO_RESUMO)
        modelo = AutoModelForCausalLM.from_pretrained(NOME_MODELO_RESUMO, dtype=torch.float32)
        modelo.eval()
        erro_carregamento = None
        print("Modelo de resumo carregado com sucesso!")
        return True
    except Exception as e:
        tokenizer, modelo = None, None
        erro_carregamento = str(e)
        print(f"Falha ao carregar o modelo de resumo: {e}")
        return False


def modelo_disponivel():
    return modelo is not None


def linhas_alertas_clima(df_alertas):
    """Uma linha por dia de alerta (data, cidade, tipo e valor), com no máximo MAX_LINHAS_ALERTA linhas."""
    if df_alertas.empty:
        return ["- Nenhum dia passou dos limites de alerta."]

    linhas = [
        f"- {linha['Data']:%d/%m}: {linha['Cidade']}, {linha['Tipo']} ({linha['Valor']})"
        for _, linha in df_alertas.iterrows()
    ]
    if len(linhas) > MAX_LINHAS_ALERTA:
        restantes = len(linhas) - MAX_LINHAS_ALERTA
        linhas = linhas[:MAX_LINHAS_ALERTA] + [f"- ... e mais {restantes} dia(s) de alerta."]
    return linhas


def linhas_resumo_clima(df_clima):
    """Uma linha por cidade com a temperatura máxima e a chuva acumulada do período."""
    return [
        f"- {cidade}: temperatura máxima de {grupo['Temp_Maxima'].max():.1f} °C "
        f"e chuva acumulada de {grupo['Chuva_mm'].sum():.1f} mm"
        for cidade, grupo in df_clima.groupby("Cidade")
    ]


def listar_noticias(df, se_vazio="- Nenhuma."):
    """Transforma as notícias em linhas de texto (título e fonte) ou devolve o aviso de que não há nenhuma."""
    linhas = [f"- {linha['Titulo']} ({linha['Fonte']})" for _, linha in df.iterrows()]
    return linhas or [se_vazio]


def montar_prompt(foco, df_clima, df_alertas, df_noticias):
    """
    Junta os dados do projeto num texto organizado para o modelo.
    df_noticias precisa ter as colunas Titulo, Fonte e Sentimento.
    Cada foco recebe só os dados de que precisa: o prompt fica menor, o modelo responde mais
    rápido e se confunde menos.
    """
    # Bloco 1: clima resumido por cidade
    linhas_clima = []
    for cidade, grupo in df_clima.groupby("Cidade"):
        linhas_clima.append(
            f"- {cidade}: temperatura média {grupo['Temperatura'].mean():.1f} °C, "
            f"máxima {grupo['Temp_Maxima'].max():.1f} °C, umidade média {grupo['Umidade'].mean():.0f}%, "
            f"chuva acumulada {grupo['Chuva_mm'].sum():.1f} mm"
        )

    # Bloco 2 (dias de alerta) e bloco 3 (notícias com o sentimento dado pelo outro modelo)
    noticias = df_noticias.head(MAX_NOTICIAS)

    periodo = f"{df_clima['Data'].min():%d/%m/%Y} a {df_clima['Data'].max():%d/%m/%Y}"

    bloco_clima = f"DADOS CLIMÁTICOS REAIS ({periodo}, fonte Open-Meteo):\n" + "\n".join(linhas_clima)
    bloco_alertas = (
        "DIAS DE ALERTA (calor a partir de 32 °C ou chuva a partir de 50 mm):\n"
        + "\n".join(linhas_alertas_clima(df_alertas))
    )

    if foco == "geral":
        linhas_noticias = [
            f"- [{linha['Sentimento']}] {linha['Titulo']} ({linha['Fonte']})" for _, linha in noticias.iterrows()
        ]
        dados = (
            bloco_clima + "\n\n" + bloco_alertas + "\n\n"
            "NOTÍCIAS AMBIENTAIS COLETADAS (com o sentimento classificado):\n" + "\n".join(linhas_noticias)
        )
    else:
        # Nos outros focos eu separo as notícias antes, em código, para o modelo não precisar
        # decidir o que é alerta (no primeiro teste ele marcou quase tudo como alerta).
        em_alerta = noticias[noticias["Sentimento"] == "Alerta"]
        outras = noticias[noticias["Sentimento"] != "Alerta"]
        bloco_em_alerta = (
            "NOTÍCIAS EM ALERTA (classificadas pelo modelo de sentimento):\n" + "\n".join(listar_noticias(em_alerta))
        )

        if foco == "alertas":
            dados = bloco_alertas + "\n\n" + bloco_em_alerta
        else:
            bloco_outras = "OUTRAS NOTÍCIAS:\n" + "\n".join(listar_noticias(outras))
            dados = bloco_em_alerta + "\n\n" + bloco_outras

    # Os dados vêm primeiro e a tarefa por último, para o formato pedido ser a última coisa que o modelo lê
    return f"{dados}\n\nTAREFA:\n{INSTRUCOES_FOCO[foco]}"


def gerar_resumo(prompt_usuario, foco="geral"):
    """Manda o prompt para o modelo e devolve o texto gerado e o tempo gasto."""
    if not modelo_disponivel():
        raise RuntimeError("O modelo de resumo não está carregado.")

    mensagens = [
        {"role": "system", "content": PROMPT_SISTEMA},
        {"role": "user", "content": prompt_usuario},
    ]
    # O próprio tokenizer monta o texto no formato de conversa que o modelo foi treinado para entender
    texto = tokenizer.apply_chat_template(mensagens, tokenize=False, add_generation_prompt=True)
    entradas = tokenizer(texto, return_tensors="pt")

    inicio = time.time()
    with torch.no_grad():
        saida = modelo.generate(
            **entradas,
            max_new_tokens=MAX_TOKENS_POR_FOCO.get(foco, MAX_TOKENS_RESPOSTA),
            do_sample=False,  # sem sorteio: o mesmo prompt gera sempre o mesmo resumo (bom para testar)
            repetition_penalty=1.1,  # evita o modelo repetir frases
        )
    tempo = time.time() - inicio

    # A saída vem com o prompt junto; pego só a parte nova que o modelo escreveu
    novos_tokens = saida[0][entradas["input_ids"].shape[1]:]
    resumo = tokenizer.decode(novos_tokens, skip_special_tokens=True).strip()
    return resumo, round(tempo, 2)


def limpar_texto_modelo(texto, titulos=()):
    """
    Deixa o texto do modelo uma linha por parágrafo (para o Streamlit mostrar as listas direito)
    e tira os títulos que o modelo escreveu por conta própria, porque o código já coloca os dele.
    """
    linhas = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha and linha.strip("*# :").upper() not in titulos:
            linhas.append(linha)
    return "\n\n".join(linhas) or "- O modelo não devolveu texto para esta parte."


def completar_resumo(foco, df_clima, df_alertas, df_noticias, texto_modelo):
    """
    Monta o resumo final. As partes com fatos (números, datas, cidades e manchetes) são escritas
    aqui pelo código, direto dos dados. O texto do modelo entra só nas partes de interpretação.
    Assim o resumo não depende de o modelo copiar números sem errar.
    """
    noticias = df_noticias.head(MAX_NOTICIAS)
    em_alerta = noticias[noticias["Sentimento"] == "Alerta"]
    linhas_em_alerta = listar_noticias(em_alerta, "- Nenhuma notícia foi classificada como alerta.")

    if foco == "alertas":
        partes = [
            "RISCOS CLIMÁTICOS", "\n".join(linhas_alertas_clima(df_alertas)),
            "NOTÍCIAS EM ALERTA", "\n".join(linhas_em_alerta),
            "AÇÕES PREVENTIVAS", limpar_texto_modelo(texto_modelo, ("AÇÕES PREVENTIVAS",)),
        ]
    elif foco == "noticias":
        partes = [
            "PRINCIPAIS TEMAS", limpar_texto_modelo(texto_modelo, ("PRINCIPAIS TEMAS",)),
            "PEDEM MAIS ATENÇÃO", "\n".join(linhas_em_alerta),
        ]
    else:
        partes = [
            "CLIMA", "\n".join(linhas_resumo_clima(df_clima)),
            limpar_texto_modelo(texto_modelo, ("CLIMA",)),
        ]

    return "\n\n".join(partes)