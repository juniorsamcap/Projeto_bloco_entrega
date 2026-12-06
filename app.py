import streamlit as st

st.set_page_config(
    page_title="Dashboard ODS 13 - Home", page_icon="🌍", layout="wide"
)


def pagina_home():
    """Conteúdo da página inicial do dashboard."""
    st.title("🌍 Dashboard ODS 13 - Monitoramento Climático")
    st.markdown("---")

    st.markdown("""
### Bem-vindo ao Sistema de Monitoramento Climático e Notícias!

Este painel junta **dados climáticos reais** e **notícias ambientais** e usa **IA local** para transformar esses dados em informação útil para o acompanhamento do ODS 13.

Use o **menu na barra lateral à esquerda** para navegar entre as seções:

* 📊 **Indicadores Climáticos:** temperatura, umidade e chuva reais de três capitais, com alertas do período.
* 📰 **Notícias & Raspagem:** notícias ambientais coletadas via web scraping.
* 📥 **Upload & Exportação:** envio de novos dados em CSV e exportação de relatórios.
* 🤖 **Análise com IA:** classificação das notícias em Alerta, Neutro ou Positivo.
* 🧠 **Resumo com IA:** resumo automático de clima + notícias, com recomendações.
""")

    st.markdown("#### Como os dados viram informação")
    st.markdown(
        "**Coleta** (notícias e Open-Meteo) → **Preparação** (limpeza, médias e alertas) → "
        "**Classificação** (sentimento das notícias) → **Prompt** → **Resumo com IA** → **Dashboard**"
    )

    st.info("👈 Selecione uma opção no menu lateral para começar a explorar.")


# Menu lateral: os nomes que aparecem na tela são definidos aqui,
# então os arquivos da pasta pages/ não precisam ser renomeados
paginas = [
    st.Page(pagina_home, title="Home", icon="🌍", default=True),
    st.Page("pages/1_📊_Indicadores_Climaticos.py", title="Indicadores Climáticos", icon="📊"),
    st.Page("pages/2_📰_Noticias_e_Raspagem.py", title="Notícias e Raspagem", icon="📰"),
    st.Page("pages/3_📥_Upload_e_Exportacao.py", title="Upload e Exportação", icon="📥"),
    st.Page("pages/4_Analise_com_IA.py", title="Análise com IA", icon="🤖"),
    st.Page("pages/5_Resumo_com_IA.py", title="Resumo com IA", icon="🧠"),
]

st.navigation(paginas).run()