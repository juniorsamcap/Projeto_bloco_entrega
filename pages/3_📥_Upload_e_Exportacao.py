import os

import pandas as pd
import requests
import streamlit as st

import clima_service

st.set_page_config(page_title="Upload e Exportação", page_icon="📥", layout="wide")

URL_API = "http://127.0.0.1:8000"
CAMINHO_HISTORICO = os.path.join("data", "historico_resumos.csv")
TAMANHO_MAXIMO_MB = 5

# O arquivo enviado precisa ter as mesmas colunas do data/clima.csv
COLUNAS_CLIMA = ["Data", "Cidade", "Temperatura", "Temp_Maxima", "Umidade", "Chuva_mm"]
COLUNAS_NUMERICAS = ["Temperatura", "Temp_Maxima", "Umidade", "Chuva_mm"]


# ---------------- FUNÇÕES AUXILIARES ----------------

@st.cache_data
def ler_csv(caminho, modificado_em):
    """
    Lê um CSV do projeto. O parâmetro modificado_em não é usado dentro da função:
    ele só existe para o cache ser refeito quando o arquivo muda (por exemplo,
    quando a página de indicadores atualiza o clima).
    """
    return pd.read_csv(caminho)


def carregar_arquivo(caminho):
    """Devolve a tabela do CSV ou None se o arquivo ainda não existe."""
    if not os.path.exists(caminho):
        return None
    return ler_csv(caminho, os.path.getmtime(caminho))


def carregar_clima_sistema():
    """Clima salvo em data/clima.csv, com a coluna Data já como data."""
    df = carregar_arquivo(clima_service.CAMINHO_CSV)
    if df is not None:
        df["Data"] = pd.to_datetime(df["Data"])
    return df


def buscar_noticias():
    """Pega as notícias pela rota GET /noticias. Devolve (tabela, mensagem de erro)."""
    try:
        resposta = requests.get(f"{URL_API}/noticias", timeout=10)
    except requests.exceptions.ConnectionError:
        return None, "A API está desligada. Abra outro terminal e rode: uvicorn api:app"

    if resposta.status_code != 200:
        try:
            mensagem = resposta.json().get("mensagem", resposta.text)
        except ValueError:
            mensagem = resposta.text
        return None, f"Erro {resposta.status_code}: {mensagem}"

    return pd.DataFrame(resposta.json()["dados"]), None


def para_csv(df):
    """
    Transforma a tabela em CSV para download. Uso utf-8-sig para o Excel do Windows
    abrir os acentos certinho, e deixo as datas no formato AAAA-MM-DD.
    No formato para Excel em português, o separador é ponto e vírgula e o decimal é
    vírgula, porque é assim que o Excel brasileiro separa as colunas.
    """
    df = df.copy()
    for coluna in df.select_dtypes(include="datetime").columns:
        df[coluna] = df[coluna].dt.strftime("%Y-%m-%d")
    if st.session_state.get("csv_excel_br", True):
        texto = df.to_csv(index=False, sep=";", decimal=",")
    else:
        texto = df.to_csv(index=False)
    return texto.encode("utf-8-sig")


def formatar_datas(df):
    """Mostra as datas como dia/mês/ano na tela. O CSV de download continua em AAAA-MM-DD."""
    df = df.copy()
    for coluna in df.select_dtypes(include="datetime").columns:
        df[coluna] = df[coluna].dt.strftime("%d/%m/%Y")
    return df


def ler_arquivo_enviado(arquivo):
    """
    Lê o CSV enviado. O separador é descoberto sozinho (vírgula ou ponto e vírgula,
    comum em arquivos salvos pelo Excel). Se der erro de acentuação, tenta latin-1.
    """
    try:
        return pd.read_csv(arquivo, sep=None, engine="python", encoding="utf-8-sig")
    except UnicodeDecodeError:
        arquivo.seek(0)
        return pd.read_csv(arquivo, sep=None, engine="python", encoding="latin-1")


def converter_datas(coluna):
    """
    Aceita datas como 2026-12-01 e como 01/12/2026 (dia primeiro, formato brasileiro).
    O que não for nenhum dos dois formatos vira vazio e a linha é descartada depois.
    """
    texto = coluna.astype(str).str.strip().str[:10]
    formato_iso = pd.to_datetime(texto, format="%Y-%m-%d", errors="coerce")
    formato_br = pd.to_datetime(texto, format="%d/%m/%Y", errors="coerce")
    return formato_iso.fillna(formato_br).dt.normalize()


def validar_clima(df):
    """
    Confere o arquivo enviado e devolve (tabela válida, avisos, total de linhas lidas).
    Se faltar coluna ou nenhuma linha servir, a tabela vem como None.
    """
    total = len(df)
    df.columns = [str(coluna).strip() for coluna in df.columns]

    faltando = [coluna for coluna in COLUNAS_CLIMA if coluna not in df.columns]
    if faltando:
        return None, [f"Faltam estas colunas no arquivo: {', '.join(faltando)}."], total

    df = df[COLUNAS_CLIMA].copy()
    df["Data"] = converter_datas(df["Data"])
    df["Cidade"] = df["Cidade"].astype(str).str.strip()
    for coluna in COLUNAS_NUMERICAS:
        # troco vírgula por ponto para aceitar números como 25,3
        texto = df[coluna].astype(str).str.replace(",", ".", regex=False)
        df[coluna] = pd.to_numeric(texto, errors="coerce")

    # Linha válida: sem campo vazio ou ilegível e com valores possíveis
    valida = (
        df["Data"].notna()
        & (df["Cidade"] != "")
        & (df["Cidade"].str.lower() != "nan")
        & df["Temperatura"].between(-50, 60)
        & df["Temp_Maxima"].between(-50, 60)
        & df["Umidade"].between(0, 100)
        & (df["Chuva_mm"] >= 0)
    )
    df = df[valida]

    avisos = []
    descartadas = total - len(df)
    if descartadas > 0:
        avisos.append(f"{descartadas} linha(s) descartada(s) por ter campo vazio, ilegível ou valor impossível.")

    repetidas = df.duplicated(subset=["Data", "Cidade"], keep="last").sum()
    if repetidas > 0:
        df = df.drop_duplicates(subset=["Data", "Cidade"], keep="last")
        avisos.append(f"{repetidas} linha(s) repetida(s) (mesma cidade e mesmo dia): ficou a última de cada.")

    if df.empty:
        return None, ["Nenhuma linha do arquivo ficou válida depois da conferência."] + avisos, total

    return df.sort_values(["Cidade", "Data"]).reset_index(drop=True), avisos, total


def bloco_download(titulo, df, nome_arquivo):
    """Mostra o nome do conjunto, quantas linhas ele tem e o botão de download."""
    st.markdown(f"**{titulo}**")
    st.caption(f"{len(df)} linhas · arquivo `{nome_arquivo}`")
    st.download_button(
        label="Baixar CSV",
        data=para_csv(df),
        file_name=nome_arquivo,
        mime="text/csv",
        key=f"baixar_{nome_arquivo}",
    )


# ---------------- ESTADO DA SESSÃO ----------------
# "envio" guarda o arquivo já conferido, para ele não se perder quando o usuário
# muda de página. "numero_envio" serve para limpar o campo de upload.
if "envio" not in st.session_state:
    st.session_state["envio"] = None
if "numero_envio" not in st.session_state:
    st.session_state["numero_envio"] = 0


# ---------------- 1. UPLOAD ----------------
st.title("📥 Upload & Exportação de Dados")

st.toggle(
    "CSV para Excel em português (separador ponto e vírgula, decimal com vírgula)",
    value=True,
    key="csv_excel_br",
    help="Ligado: abre direto nas colunas certas no Excel brasileiro. "
    "Desligado: CSV padrão, com vírgula, para usar em Python e outros sistemas.",
)

st.subheader("1. Enviar dados climáticos")
st.write(
    "O arquivo CSV precisa ter as mesmas colunas do `data/clima.csv`: "
    "`Data`, `Cidade`, `Temperatura`, `Temp_Maxima`, `Umidade` e `Chuva_mm`. "
    f"O tamanho máximo é de {TAMANHO_MAXIMO_MB} MB."
)
st.download_button(
    label="Baixar modelo de arquivo (só o cabeçalho)",
    data=para_csv(pd.DataFrame(columns=COLUNAS_CLIMA)),
    file_name="modelo_clima.csv",
    mime="text/csv",
)

arquivo = st.file_uploader(
    "Envie um CSV com dados climáticos:",
    type=["csv"],
    key=f"upload_{st.session_state['numero_envio']}",
)

if arquivo is not None:
    if arquivo.size == 0:
        st.error("O arquivo está vazio.")
    elif arquivo.size > TAMANHO_MAXIMO_MB * 1024 * 1024:
        st.error(f"O arquivo passa de {TAMANHO_MAXIMO_MB} MB. Envie um arquivo menor.")
    else:
        try:
            bruto = ler_arquivo_enviado(arquivo)
        except pd.errors.EmptyDataError:
            st.error("O arquivo está vazio.")
        except Exception as erro:
            st.error(f"Não consegui ler o arquivo como CSV: {erro}")
        else:
            tabela, avisos, total = validar_clima(bruto)
            if tabela is None:
                for aviso in avisos:
                    st.error(aviso)
            else:
                st.session_state["envio"] = {
                    "nome": arquivo.name,
                    "tabela": tabela,
                    "avisos": avisos,
                    "total": total,
                }

envio = st.session_state["envio"]

if envio is not None:
    tabela = envio["tabela"]
    st.success(f"Arquivo em uso: {envio['nome']}")
    for aviso in envio["avisos"]:
        st.warning(aviso)

    col1, col2, col3 = st.columns(3)
    col1.metric("Linhas lidas", envio["total"])
    col2.metric("Linhas válidas", len(tabela))
    col3.metric("Linhas descartadas", envio["total"] - len(tabela))
    st.caption(
        f"Período: {tabela['Data'].min():%d/%m/%Y} a {tabela['Data'].max():%d/%m/%Y} · "
        f"Cidades: {', '.join(sorted(tabela['Cidade'].unique()))}"
    )

    st.dataframe(formatar_datas(tabela.head(10)))

    # O arquivo enviado passa pelas mesmas regras de alerta do dashboard
    st.markdown("#### Alertas encontrados no arquivo enviado")
    st.caption(f"Calor a partir de {clima_service.LIMITE_CALOR:.0f} °C e chuva a partir de {clima_service.LIMITE_CHUVA:.0f} mm.")
    alertas = clima_service.identificar_alertas(tabela)
    if alertas.empty:
        st.info("Nenhum dia do arquivo passou dos limites de alerta.")
    else:
        st.dataframe(formatar_datas(alertas))

    st.markdown("#### Temperatura máxima por cidade")
    st.line_chart(tabela.pivot_table(index="Data", columns="Cidade", values="Temp_Maxima"))

    # Junta o arquivo com o clima que o sistema já tem. Se o mesmo dia e cidade
    # existir nos dois, vale o valor do arquivo enviado.
    clima_sistema = carregar_clima_sistema()
    if clima_sistema is not None:
        juntos = (
            pd.concat([clima_sistema, tabela], ignore_index=True)
            .drop_duplicates(subset=["Data", "Cidade"], keep="last")
            .sort_values(["Cidade", "Data"])
        )
        st.markdown("#### Dados do sistema + arquivo enviado")
        st.caption(
            f"O sistema tem {len(clima_sistema)} registros e o arquivo trouxe {len(tabela)}. "
            f"Juntos, sem repetir cidade e dia, ficam {len(juntos)}. O `data/clima.csv` não é alterado."
        )
        st.download_button(
            label="Baixar dados juntos (CSV)",
            data=para_csv(juntos),
            file_name="clima_sistema_mais_envio.csv",
            mime="text/csv",
        )

    if st.button("Remover arquivo enviado"):
        st.session_state["envio"] = None
        st.session_state["numero_envio"] += 1
        st.rerun()

st.markdown("---")

# ---------------- 2. EXPORTAÇÃO ----------------
st.subheader("2. Exportar os dados do sistema")
st.caption("São os dados reais do projeto, os mesmos usados nos gráficos e nos resumos.")

col_a, col_b = st.columns(2)

with col_a:
    clima = carregar_clima_sistema()
    if clima is None:
        st.info("Ainda não existe `data/clima.csv`. Abra a página de Indicadores Climáticos para coletar.")
    else:
        bloco_download("Clima das 3 cidades (Open-Meteo)", clima, "clima.csv")

    st.markdown("")
    if clima is not None:
        alertas_sistema = clima_service.identificar_alertas(clima)
        if alertas_sistema.empty:
            st.markdown("**Alertas de clima**")
            st.caption("Nenhum dia passou dos limites no período salvo.")
        else:
            bloco_download("Alertas de clima do período salvo", alertas_sistema, "alertas_clima.csv")

with col_b:
    noticias, erro_api = buscar_noticias()
    if noticias is None:
        st.warning(erro_api)
    else:
        bloco_download("Notícias coletadas (pela API)", noticias, "noticias.csv")

    st.markdown("")
    historico = carregar_arquivo(CAMINHO_HISTORICO)
    if historico is None:
        st.markdown("**Histórico de resumos**")
        st.caption("Ainda não há resumos gerados. Use a página Resumo com IA.")
    else:
        bloco_download("Histórico de resumos com IA", historico, "historico_resumos.csv")