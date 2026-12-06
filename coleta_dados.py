import os
import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Boas práticas adotadas na coleta (scraping responsável):
# - só portais públicos, sem login, sem cadastro e sem dados pessoais (apenas títulos de notícias)
# - antes de acessar cada fonte, o robots.txt do site é lido e a coleta só segue se a página for permitida
# - existe uma pausa antes de cada acesso, e se o site pedir uma espera maior (Crawl-delay), vale a maior
# - o robô se identifica com um User-Agent próprio, em vez de se passar por um navegador comum
# - são acessadas só 2 páginas (uma por fonte), com limite de notícias por fonte, para não pesar nos servidores

# Fontes abertas de notícias ambientais (portais públicos)
FONTES = {
    "Agência Brasil - Meio Ambiente": "https://agenciabrasil.ebc.com.br/meio-ambiente",
    "Ministério do Meio Ambiente - Notícias": "https://www.gov.br/mma/pt-br/noticias",
}

# Nome com que o robô se apresenta aos sites (também é usado para ler as regras do robots.txt)
USER_AGENT = "ProjetoAcademicoODS13/3.0"

# Quantidade máxima de notícias por fonte, para a coleta continuar rápida
LIMITE_POR_FONTE = 10

# Pausa mínima, em segundos, antes de acessar cada fonte
INTERVALO_MINIMO = 5

# Tempo máximo, em segundos, para uma página carregar antes de desistir dela
TEMPO_MAXIMO_PAGINA = 30

# Textos que aparecem na página mas não são notícias (menus, avisos etc.)
TERMOS_IGNORADOS = [
    "pular para",
    "conteúdo principal",
    "menu",
    "busca",
    "cookie",
    "agência brasil",
    "acesso à informação",
    "mapa do site",
    "agenda pública",  # agenda do ministro não é notícia
]


def consultar_robots(url):
    """
    Lê o robots.txt do site e diz se a coleta dessa página é permitida.
    Devolve (liberado, espera, motivo). A espera é o tempo, em segundos, que preciso aguardar
    antes de acessar a página: o maior valor entre o intervalo mínimo e o Crawl-delay do site.
    """
    partes = urlparse(url)
    url_robots = f"{partes.scheme}://{partes.netloc}/robots.txt"

    try:
        resposta = requests.get(url_robots, headers={"User-Agent": USER_AGENT}, timeout=10)
    except requests.exceptions.RequestException:
        return False, INTERVALO_MINIMO, "não consegui ler o robots.txt, então não coletei por segurança"

    if resposta.status_code >= 500:
        return False, INTERVALO_MINIMO, f"o servidor devolveu erro {resposta.status_code} no robots.txt, então não coletei"

    if resposta.status_code != 200:
        # Sem arquivo robots.txt (por exemplo, erro 404), o site não declara nenhuma restrição
        return True, INTERVALO_MINIMO, f"site sem robots.txt (status {resposta.status_code}), sem restrições declaradas"

    regras = RobotFileParser()
    regras.parse(resposta.text.splitlines())

    if not regras.can_fetch(USER_AGENT, url):
        return False, INTERVALO_MINIMO, "o robots.txt não autoriza o acesso a essa página"

    espera_do_site = regras.crawl_delay(USER_AGENT)
    espera = max(INTERVALO_MINIMO, espera_do_site or 0)

    motivo = "o robots.txt permite o acesso"
    if espera_do_site:
        motivo += f" e pede {espera_do_site} s entre acessos (Crawl-delay)"
    return True, espera, motivo


def criar_navegador():
    """Configura o Chrome em modo invisível (headless) e devolve o navegador pronto."""
    options = webdriver.ChromeOptions()
    options.add_argument("--headless")  # Roda sem abrir a janela do Chrome
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument(f"user-agent={USER_AGENT}")

    service = Service(ChromeDriverManager().install())
    navegador = webdriver.Chrome(service=service, options=options)
    navegador.set_page_load_timeout(TEMPO_MAXIMO_PAGINA)
    return navegador


def baixar_html(driver, url):
    """Usa o Selenium para abrir a página e devolve o HTML completo já carregado."""
    driver.get(url)
    time.sleep(3)  # Aguarda o carregamento completo do DOM
    return driver.page_source


def extrair_noticias(html, nome_fonte):
    """Usa o BeautifulSoup para ler o HTML e separar os títulos das notícias."""
    soup = BeautifulSoup(html, "html.parser")

    noticias = []
    titulos_vistos = set()

    # Os títulos das notícias costumam ficar dentro das tags h2 e h3
    for tag in soup.find_all(["h2", "h3"]):
        texto = tag.get_text(strip=True)

        # Filtro de relevância: tamanho de manchete, sem repetição e sem textos de menu
        if not texto or not (30 <= len(texto) <= 180) or texto in titulos_vistos:
            continue
        if any(termo in texto.lower() for termo in TERMOS_IGNORADOS):
            continue

        titulos_vistos.add(texto)
        noticias.append(
            {
                "Titulo": texto,
                "Tamanho_Titulo": len(texto),
                "Qtd_Palavras": len(texto.split()),
                "Fonte": nome_fonte,
            }
        )

        if len(noticias) >= LIMITE_POR_FONTE:
            break

    return noticias


def salvar_csv(noticias):
    """Salva as notícias coletadas em data/noticias.csv."""
    os.makedirs("data", exist_ok=True)
    caminho_csv = os.path.join("data", "noticias.csv")
    pd.DataFrame(noticias).to_csv(caminho_csv, index=False, encoding="utf-8")
    return caminho_csv


if __name__ == "__main__":
    print("Iniciando a coleta de dados (Selenium + BeautifulSoup)...")

    todas_noticias = []
    driver = None

    try:
        driver = criar_navegador()

        for nome_fonte, url in FONTES.items():
            print(f"\nColetando: {nome_fonte}")
            try:
                # Primeiro confiro o robots.txt e só sigo se a página for permitida
                liberado, espera, motivo = consultar_robots(url)
                print(f"  -> robots.txt: {motivo}.")
                if not liberado:
                    print("  -> Fonte ignorada.")
                    continue

                print(f"  -> Aguardando {espera:.0f} s antes de acessar a página...")
                time.sleep(espera)

                html = baixar_html(driver, url)
                noticias = extrair_noticias(html, nome_fonte)
                todas_noticias.extend(noticias)
                print(f"  -> {len(noticias)} notícias encontradas.")
            except Exception as e:
                # Se uma fonte falhar, as outras continuam sendo coletadas
                print(f"  -> Erro ao coletar essa fonte: {e}")

        if todas_noticias:
            caminho = salvar_csv(todas_noticias)
            print(f"\nSucesso! {len(todas_noticias)} notícias salvas em '{caminho}'.")
        else:
            print("\nNenhuma notícia válida foi encontrada nas fontes.")

    except Exception as e:
        print(f"Erro ao iniciar o navegador: {e}")

    finally:
        if driver:
            driver.quit()  # Encerra a instância do navegador