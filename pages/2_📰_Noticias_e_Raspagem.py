import random
import re
from collections import Counter

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="Notícias Climáticas", page_icon="📰", layout="wide")

# Endereço da API FastAPI rodando localmente (uvicorn api:app)
URL_API = "http://127.0.0.1:8000"

# Palavras que aparecem em quase toda manchete e não dizem nada sobre o assunto.
# Também tem algumas em inglês, porque o portal do Ministério publica manchetes nesse idioma.
PALAVRAS_COMUNS = {
    "que", "com", "para", "por", "uma", "uns", "umas", "dos", "das", "nos", "nas", "aos",
    "pelo", "pela", "pelos", "pelas", "num", "numa", "sobre", "sob", "entre", "desde",
    "até", "após", "antes", "depois", "durante", "contra", "sem", "mais", "menos", "mas",
    "como", "quando", "onde", "quem", "qual", "quais", "cada", "todo", "toda", "todos",
    "todas", "muito", "muita", "muitos", "muitas", "seu", "sua", "seus", "suas", "dele",
    "dela", "deles", "delas", "este", "esta", "estes", "estas", "esse", "essa", "esses",
    "essas", "isso", "isto", "não", "são", "foi", "foram", "ser", "está", "estão", "tem",
    "têm", "ter", "vai", "vão", "pode", "podem", "deve", "devem", "faz", "fazer", "já",
    "ainda", "também", "só", "então", "the", "and", "for", "with", "from", "that", "this",
    "are", "was", "were", "will", "has", "have", "its", "new", "not", "but", "you", "your",
}

# Cores da nuvem (as mesmas usadas nos gráficos do projeto)
CORES_NUVEM = ["#4E79A7", "#F28E2B", "#59A14F", "#E15759", "#76B7B2"]

LARGURA_NUVEM = 1000  # largura usada para organizar as palavras (em pixels)


class ErroDaApi(Exception):
    """Erro devolvido pela API. Como a função do cache levanta esse erro, a resposta ruim não fica guardada."""


def texto_erro_api(resposta):
    """Monta a mensagem de erro padronizada que a API devolve."""
    try:
        mensagem = resposta.json().get("mensagem", resposta.text)
    except ValueError:
        mensagem = resposta.text
    return f"Erro {resposta.status_code}: {mensagem}"


def mostrar_erro_api(resposta):
    """Mostra a mensagem de erro padronizada que a API devolve."""
    st.error(texto_erro_api(resposta))


# Guarda a lista por 5 minutos para não chamar a API a cada clique na página
@st.cache_data(ttl=300, show_spinner=False)
def consultar_noticias():
    """Consulta a rota GET /noticias da API e devolve a lista de notícias."""
    resposta = requests.get(f"{URL_API}/noticias", timeout=10)
    if resposta.status_code != 200:
        raise ErroDaApi(texto_erro_api(resposta))
    return resposta.json()["dados"]


def buscar_noticias():
    """Devolve a lista de notícias (do cache ou da API). Se der erro, mostra a mensagem e devolve None."""
    try:
        return consultar_noticias()
    except requests.exceptions.ConnectionError:
        st.error("Não foi possível conectar à API. Abra outro terminal e rode: uvicorn api:app")
        return None
    except ErroDaApi as erro:
        st.error(str(erro))
        return None


def enviar_noticia(titulo, fonte):
    """Envia uma nova notícia para a rota POST /noticias da API."""
    try:
        resposta = requests.post(
            f"{URL_API}/noticias",
            json={"Titulo": titulo, "Fonte": fonte},
            timeout=10,
        )
    except requests.exceptions.ConnectionError:
        st.error("Não foi possível conectar à API. Abra outro terminal e rode: uvicorn api:app")
        return False

    if resposta.status_code != 200:
        mostrar_erro_api(resposta)
        return False

    # A lista guardada ficou desatualizada, então apago para a notícia nova aparecer na tabela
    consultar_noticias.clear()
    st.sidebar.success(resposta.json()["mensagem"])
    return True


def contar_palavras(titulos, quantidade):
    """
    Conta as palavras mais usadas nas manchetes. Tudo vira minúsculo, ficam só palavras
    com 3 letras ou mais e as palavras comuns da lista acima são ignoradas.
    """
    palavras = []
    for titulo in titulos:
        for palavra in re.findall(r"[A-Za-zÀ-ÿ]+", str(titulo).lower()):
            if len(palavra) >= 3 and palavra not in PALAVRAS_COMUNS:
                palavras.append(palavra)
    return Counter(palavras).most_common(quantidade)


def montar_nuvem(contagem):
    """
    Monta o gráfico da nuvem. O tamanho da letra é proporcional a quantas vezes a palavra
    aparece. As palavras são colocadas em linhas, centralizadas, e a ordem é sorteada com
    uma semente fixa para a nuvem não mudar toda vez que a página atualiza.
    """
    palavras = sorted(contagem, key=lambda item: (-item[1], item[0]))
    random.Random(7).shuffle(palavras)

    menor = min(freq for _, freq in palavras)
    maior = max(freq for _, freq in palavras)

    # Tamanho da letra entre 16 e 54 pixels
    def tamanho_letra(freq):
        if maior == menor:
            return 32
        return 16 + (freq - menor) / (maior - menor) * 38

    # Separa as palavras em linhas, sem passar da largura da nuvem
    espaco = 18
    linhas = []
    atual, largura_atual = [], 0
    for palavra, freq in palavras:
        tamanho = tamanho_letra(freq)
        largura = len(palavra) * tamanho * 0.68  # largura aproximada da palavra na tela
        if atual and largura_atual + espaco + largura > LARGURA_NUVEM - 40:
            linhas.append((atual, largura_atual))
            atual, largura_atual = [], 0
        largura_atual += largura if not atual else espaco + largura
        atual.append((palavra, freq, tamanho, largura))
    linhas.append((atual, largura_atual))

    # Posição de cada palavra: linhas de cima para baixo, centralizadas na horizontal
    xs, ys, textos, freqs, tamanhos = [], [], [], [], []
    topo = 0
    for itens, largura_linha in linhas:
        altura = max(item[2] for item in itens) * 1.5
        x = (LARGURA_NUVEM - largura_linha) / 2
        for palavra, freq, tamanho, largura in itens:
            xs.append(x + largura / 2)
            ys.append(-(topo + altura / 2))
            textos.append(palavra)
            freqs.append(freq)
            tamanhos.append(tamanho)
            x += largura + espaco
        topo += altura

    cores = [CORES_NUVEM[i % len(CORES_NUVEM)] for i in range(len(textos))]

    grafico = go.Figure(
        go.Scatter(
            x=xs, y=ys, text=textos, customdata=freqs,
            mode="text+markers",
            textfont=dict(size=tamanhos, color=cores),
            marker=dict(size=24, opacity=0),  # bolinhas invisíveis, só para o mouse achar a palavra
            hovertemplate="<b>%{text}</b><br>%{customdata} vez(es)<extra></extra>",
            showlegend=False,
        )
    )
    grafico.update_xaxes(visible=False, range=[0, LARGURA_NUVEM], fixedrange=True)
    grafico.update_yaxes(visible=False, range=[-topo - 10, 10], fixedrange=True)
    grafico.update_layout(height=int(topo) + 30, margin=dict(l=0, r=0, t=0, b=0), hoverdistance=40)
    return grafico


st.title("📰 Notícias & Raspagem Web")
st.caption("Dados coletados com Selenium + BeautifulSoup e consultados pela API FastAPI (GET /noticias).")

# ---------------- CADASTRO (POST) - barra lateral ----------------
# Fica antes da listagem para que a notícia nova já apareça na tabela logo após o envio
st.sidebar.header("➕ Cadastrar Nova Notícia")
st.sidebar.caption("A notícia é enviada para a API (POST /noticias), que valida os dados e salva no CSV.")

with st.sidebar.form("form_noticia", clear_on_submit=True):
    titulo = st.text_input("Título da notícia")
    fonte = st.text_input("Fonte", value="Envio via Dashboard")
    enviar = st.form_submit_button("Enviar para a API")

if enviar:
    enviar_noticia(titulo, fonte)

# Força uma nova consulta à API (útil depois de rodar o coleta_dados.py de novo)
if st.sidebar.button("🔄 Atualizar notícias"):
    consultar_noticias.clear()

# ---------------- LISTAGEM (GET) ----------------
noticias = buscar_noticias()

if noticias:
    df_noticias = pd.DataFrame(noticias)

    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Notícias Coletadas", len(df_noticias))
    col2.metric("Média de Palavras por Título", f"{df_noticias['Qtd_Palavras'].mean():.1f}")
    col3.metric("Maior Título (Caracteres)", df_noticias["Tamanho_Titulo"].max())

    st.markdown("---")
    st.markdown("### Tabela de Headlines Coletadas")
    st.dataframe(df_noticias[["Titulo", "Qtd_Palavras", "Fonte"]], width="stretch")

    # ---------------- NUVEM DE PALAVRAS ----------------
    st.markdown("---")
    st.markdown("### Nuvem de Palavras das Manchetes")
    st.caption(
        "Quanto maior a palavra, mais vezes ela aparece nas manchetes. "
        "Passe o mouse sobre uma palavra para ver a contagem."
    )

    # Os filtros escolhidos ficam guardados no session_state, então continuam iguais
    # se eu for para outra página e voltar (o Streamlit apaga o estado dos widgets ao trocar de página)
    filtro1, filtro2 = st.columns(2)
    fontes = ["Todas"] + sorted(df_noticias["Fonte"].unique())
    fonte_guardada = st.session_state.get("nuvem_fonte", "Todas")
    posicao_fonte = fontes.index(fonte_guardada) if fonte_guardada in fontes else 0

    fonte_nuvem = filtro1.selectbox("Fonte das notícias:", fontes, index=posicao_fonte, key="campo_nuvem_fonte")
    qtd_palavras = filtro2.slider(
        "Quantidade de palavras:", min_value=10, max_value=60,
        value=st.session_state.get("nuvem_qtd", 30), step=5, key="campo_nuvem_qtd",
    )

    st.session_state["nuvem_fonte"] = fonte_nuvem
    st.session_state["nuvem_qtd"] = qtd_palavras

    df_nuvem = df_noticias
    if fonte_nuvem != "Todas":
        df_nuvem = df_noticias[df_noticias["Fonte"] == fonte_nuvem]

    contagem = contar_palavras(df_nuvem["Titulo"], qtd_palavras)
    if contagem:
        st.plotly_chart(montar_nuvem(contagem), width="stretch")
        st.caption(f"Calculada com {len(df_nuvem)} manchetes. Palavras comuns como 'para' e 'com' ficam de fora.")
    else:
        st.info("Não há palavras suficientes para montar a nuvem com esse filtro.")

elif noticias == []:
    st.warning("Nenhuma notícia cadastrada ainda. Execute o script `coleta_dados.py` para gerar os dados.")