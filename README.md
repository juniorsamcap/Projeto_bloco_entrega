# 🌍 Dashboard ODS 13 - Monitoramento Climático

Aplicação web interativa que junta dados climáticos reais e notícias ambientais e usa IA local para classificar notícias e gerar resumos com insights, alinhada ao **ODS 13 (Ação Contra a Mudança Global do Clima)** da ONU.

Este repositório é a **versão final** do meu Projeto de Bloco. A evolução dos trabalhos anteriores (TP1 a TP5) está no repositório [Projeto_bloco](https://github.com/juniorsamcap/Projeto_bloco), que continua como foi entregue.

---

## 📌 Sobre o Projeto
Gestores locais, ONGs e voluntários precisam acompanhar o clima e as notícias ambientais, mas essas informações ficam espalhadas em vários sites. Este painel reúne tudo num lugar só:

- **clima real** de São Paulo, Rio de Janeiro e Curitiba (API Open-Meteo), com alertas de calor e chuva;
- **notícias ambientais** coletadas de portais públicos (Selenium + BeautifulSoup), respeitando o robots.txt de cada site;
- um **modelo de IA de sentimento** que marca cada notícia como Alerta, Neutro ou Positivo;
- um **modelo de IA generativo** que lê tudo e escreve um resumo com recomendações.

Os dois modelos rodam **localmente, na CPU**, sem nuvem e sem custo.

---

## ⚙️ Funcionalidades
O dashboard tem um menu lateral com seis itens:

- 🌍 **Home:** apresentação do projeto e do caminho dos dados.
- 📊 **Indicadores Climáticos:** temperatura, umidade e chuva reais, com filtros de período, cidade e indicador, métricas e alertas do período. Na parte de estatística há um boxplot que compara as 3 cidades (ele não segue o filtro de cidade, de propósito), um mapa de correlação e uma tabela-resumo.
- 📰 **Notícias e Raspagem:** manchetes coletadas, nuvem de palavras interativa, cadastro de nova notícia pela API e botão para atualizar a lista.
- 📥 **Upload e Exportação:** envio de um CSV de clima (até 5 MB) com validação, modelo de arquivo para baixar e exportação dos dados do sistema, com opção de CSV para Excel em português.
- 🤖 **Análise com IA:** análise de sentimento de uma notícia ou de todas, com panorama em gráfico.
- 🧠 **Resumo com IA:** resumo automático de clima + notícias com três focos (panorama geral, riscos e alertas, só notícias), gráficos, prompt visível e histórico.

Os gráficos são todos feitos em **Plotly** (a nuvem de palavras também). Por trás de tudo existe uma **API REST (FastAPI)** com rotas documentadas no Swagger, Response Models e tratamento de erros.

---

## 🖼️ Prints do projeto
Tirei todos os prints no meu computador, com o dashboard e a API rodando. Os arquivos ficam na pasta `docs/prints/`.

### Dashboard

**Home e menu lateral**

![Home com o menu lateral](docs/prints/01_menu_home.png)

**Indicadores Climáticos: série temporal das 3 cidades, com os filtros na lateral**

![Indicadores Climáticos, série temporal](docs/prints/02_indicadores_temporal.png)

**Indicadores Climáticos: alertas do período**

![Indicadores Climáticos, alertas do período](docs/prints/02b_indicadores_alertas.png)

**Indicadores Climáticos: estatística (boxplot, mapa de correlação e tabela-resumo)**

![Indicadores Climáticos, estatística](docs/prints/03_indicadores_estatistica.png)

**Notícias e Raspagem: nuvem de palavras das manchetes**

![Nuvem de palavras das manchetes](docs/prints/04_noticias_nuvem.png)

**Notícias e Raspagem: tabela das manchetes coletadas**

![Tabela das manchetes](docs/prints/04b_noticias_tabela.png)

**Upload e Exportação: validação de um CSV de teste (5 linhas lidas, 3 válidas e 2 descartadas)**

![Upload com validação](docs/prints/05_upload_validacao.png)

**Upload e Exportação: exportação dos dados do sistema**

![Exportação dos dados](docs/prints/06_exportacao.png)

**Cache: primeira vez que o panorama é calculado**

![Cache, primeira vez](docs/prints/07_cache_primeira_vez.png)

**Cache: segunda vez, já vindo do cache**

![Cache, segunda vez](docs/prints/08_cache_segunda_vez.png)

**Resumo com IA: resumo gerado**

![Resumo com IA](docs/prints/09_resumo_ia.png)

**Resumo com IA: prompt enviado ao modelo**

![Prompt do resumo](docs/prints/10_resumo_prompt.png)

### API

**Swagger: visão geral das rotas**

![Swagger, visão geral](docs/prints/11_swagger_docs.png)

**Swagger: rota `POST /llm/resumo`**

![Swagger, resumo](docs/prints/11b_swagger_resumo.png)

**Inicialização da API, com os dois modelos carregados**

![Inicialização da API](docs/prints/12_api_inicializacao.png)

**Testes dos erros da API (6 de 6 com o status esperado)**

![Testes de erro](docs/prints/13_terminal_erros.png)

### Coleta e histórico

**Coleta ética de notícias (robots.txt, espera entre acessos e total coletado)**

![Coleta ética](docs/prints/14_coleta_etica.png)

**Histórico de commits do repositório**

![Commits no GitHub](docs/prints/15_commits_github.png)

---

## 🛠️ Tecnologias
- **Python 3.14.6** (Windows)
- **Streamlit** e **Plotly** - dashboard e gráficos
- **FastAPI + Uvicorn** - API REST
- **Selenium + BeautifulSoup** - coleta de notícias
- **Requests + Open-Meteo** - dados climáticos reais
- **HuggingFace Transformers + PyTorch** - modelos de IA locais
- **Pandas** - manipulação dos dados

Modelos usados:
- `cardiffnlp/twitter-xlm-roberta-base-sentiment` - sentimento das notícias (~1,1 GB)
- `Qwen/Qwen2.5-0.5B-Instruct` - resumo com IA generativa (~1 GB, licença Apache 2.0)

---

## 📁 Estrutura do Projeto
```
Projeto_bloco_entrega/
├── app.py                  # Home e menu de navegação do dashboard
├── api.py                  # API FastAPI
├── llm_service.py          # Modelo de sentimento das notícias
├── resumo_service.py       # Modelo de resumo e montagem do prompt
├── clima_service.py        # Coleta do clima real (Open-Meteo) e alertas
├── coleta_dados.py         # Coleta de notícias (Selenium + BeautifulSoup)
├── avaliar_modelos.py      # Comparação dos modelos de sentimento
├── testar_erros.py         # Testa as respostas de erro da API e salva o log
├── requirements.txt        # Dependências com versões fixas
├── .streamlit/
│   └── config.toml         # Configuração do Streamlit
├── data/
│   ├── noticias.csv             # Notícias coletadas
│   ├── clima.csv                # Último clima coletado (reserva sem internet)
│   ├── avaliacao_modelos.csv    # Comparação dos modelos de sentimento
│   └── historico_resumos.csv    # Registro de todos os resumos gerados
├── docs/
│   ├── project_charter.md       # TDSP: problema, metas e métricas
│   ├── data_summary_report.md   # TDSP: fontes, coleta e dados
│   ├── crisp_dm.md              # CRISP-DM: fases e iterações
│   ├── escolha_modelo.md        # Escolha do modelo de sentimento
│   ├── relatorio_final.md       # Modelo de resumo, prompt, testes e limitações
│   ├── evidencias/              # Log dos testes de erro da API
│   └── prints/                  # Prints do dashboard, da API e da coleta
└── pages/
    ├── 1_📊_Indicadores_Climaticos.py
    ├── 2_📰_Noticias_e_Raspagem.py
    ├── 3_📥_Upload_e_Exportacao.py
    ├── 4_Analise_com_IA.py
    └── 5_Resumo_com_IA.py
```

---

## 🚀 Como Executar o Projeto Localmente (Windows)

### O que precisa ter instalado
- Windows com PowerShell
- Python 3.14 (usei a 3.14.6) e Git
- Google Chrome (só para a coleta de notícias)
- cerca de 8 GB de RAM e 3 GB livres em disco para os modelos
- internet na primeira execução (para baixar os modelos)

### 1. Clone o repositório
```powershell
git clone https://github.com/juniorsamcap/Projeto_bloco_entrega.git
cd Projeto_bloco_entrega
```

### 2. Crie e ative o ambiente virtual
```powershell
python -m venv .venv
.venv\Scripts\activate
```
> Se aparecer erro de "execução de scripts desabilitada", rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo.

### 3. Instale as dependências
```powershell
python -m pip install -r requirements.txt
```

### 4. (Opcional) Atualize as notícias e o clima
Os arquivos `data/noticias.csv` e `data/clima.csv` já vêm preenchidos, então o projeto roda sem esse passo. Para coletar de novo:
```powershell
python coleta_dados.py
python clima_service.py
```
> A coleta de notícias precisa do Google Chrome e de internet. Ela demora um pouco, porque espera alguns segundos entre as fontes (veja "Coleta ética" abaixo). O clima também é atualizado sozinho quando a página de indicadores é aberta.

### 5. Ligue a API (Terminal 1)
```powershell
uvicorn api:app
```
Aguarde **"Modelo carregado com sucesso!"**, **"Modelo de resumo carregado com sucesso!"** e **"Application startup complete"**.
> Na primeira execução os dois modelos (~2 GB no total) são baixados da HuggingFace. Nas próximas vezes eles carregam direto do computador, sem internet. Com 8 GB de RAM, o carregamento pode demorar alguns minutos; fechar abas do navegador ajuda.

### 6. Ligue o dashboard (Terminal 2)
Abra um segundo terminal, ative o ambiente virtual (`.venv\Scripts\activate`) e rode:
```powershell
streamlit run app.py
```
O dashboard abre em **http://localhost:8501**.

> A API e o dashboard precisam ficar ligados ao mesmo tempo, cada um no seu terminal.

### 7. Como conferir que está tudo funcionando
1. Na **Home**, o menu lateral mostra os 6 itens.
2. Em **Indicadores Climáticos**, aparecem as métricas, o gráfico e a tabela "Alertas do Período".
3. Em **Notícias e Raspagem**, a tabela e a nuvem de palavras mostram as manchetes (isso só funciona com a API ligada).
4. Em **Análise com IA**, o botão "Analisar todas as notícias" classifica as manchetes.
5. Em **Resumo com IA**, escolha um foco e gere o resumo. No meu computador leva de 19 a 33 s; em máquinas com menos memória pode levar bem mais.

---

## 🔗 Como as partes conversam (integração local)
```
Navegador (localhost:8501)
        │
        ▼
Streamlit (app.py + pages/)  ──requests──►  FastAPI (127.0.0.1:8000)
        │                                        │
        │                                        ├── llm_service.py     → XLM-RoBERTa (sentimento)
        ▼                                        ├── resumo_service.py  → Qwen2.5-0.5B (resumo)
clima_service.py → Open-Meteo                    └── data/noticias.csv, historico_resumos.csv
```
- O dashboard fala com a API por HTTP, no endereço `http://127.0.0.1:8000`. Sem a API ligada, as páginas que dependem dela não funcionam.
- Os dois modelos são carregados **uma vez**, quando a API liga, e ficam na memória. Por isso o primeiro start demora, mas depois cada pedido é rápido.
- Depois do primeiro download, os modelos ficam no cache da HuggingFace (pasta `.cache\huggingface` do usuário do Windows) e funcionam sem internet.
- O clima é buscado direto pelo `clima_service.py`, tanto pelo dashboard quanto pela API, e usa o `data/clima.csv` como reserva se a internet cair.

---

## 🧭 Menu de navegação
O menu lateral é montado no `app.py` com `st.navigation` e `st.Page`. A Home é uma função do próprio `app.py` e as outras cinco páginas são os arquivos da pasta `pages/`, com o nome que aparece no menu definido no código.

---

## ⚡ Cache e session_state
Usei os dois recursos do Streamlit para o dashboard não refazer trabalho à toa e para lembrar escolhas ao trocar de página.

| Onde | O que guarda | Como funciona |
|---|---|---|
| Página 2 (Notícias) | Lista de notícias vinda da API | `st.cache_data` por 5 minutos. O cache é limpo quando cadastro uma notícia nova ou clico em "Atualizar notícias" |
| Página 2 (Notícias) | Filtros da nuvem de palavras (fonte e quantidade) | `st.session_state`: os filtros continuam iguais depois de ir para outra página e voltar |
| Página 4 (Análise com IA) | Classificação de cada título | `st.cache_data` por 1 hora: o mesmo título não é classificado duas vezes |
| Página 4 (Análise com IA) | Resultado da análise de um texto e panorama de todas as notícias | `st.session_state`, com um botão "Limpar análises guardadas" |

Medição no meu computador (06/12/2026): o panorama de 14 notícias levou **entre 1,5 s e 1,6 s** na primeira vez (duas medições) e **0,0 s** na segunda. Apertar F5 no navegador reinicia a sessão e zera o `session_state`, o que é o comportamento normal do Streamlit.

---

## 🕷️ Coleta ética de notícias
O `coleta_dados.py` segue estas regras:
- lê o **robots.txt** de cada site antes de coletar. Se o caminho estiver liberado, coleta. Se o arquivo não existir (404), também coleta. Se o site responder com erro de servidor ou der falha de rede, a fonte é ignorada;
- respeita o **Crawl-delay** quando o site pede e espera no mínimo **5 segundos** entre as fontes;
- usa limite de **30 segundos** para carregar cada página;
- se identifica com um User-Agent próprio (`ProjetoAcademicoODS13/3.0`);
- coleta no máximo **10 notícias por fonte**, de **2 páginas públicas**, e só os **títulos**. Não há login nem dados pessoais.

Na coleta de 06/12/2026 a Agência Brasil pediu 10 s de espera, o Ministério do Meio Ambiente usou a pausa mínima de 5 s, e vieram 4 + 10 = 14 manchetes.

---

## 🧠 Como o resumo é montado
O modelo de resumo é pequeno (0,5 bilhão de parâmetros) e, nos meus testes, errava quando precisava escrever fatos: na primeira versão ele inventou uma cidade. Por isso, hoje o **código escreve os fatos** (clima por cidade, dias de alerta e manchetes em alerta) e o **modelo escreve só a interpretação** (temas, recomendações e ações preventivas). O prompt enviado aparece na tela e cada resumo fica salvo em `data/historico_resumos.csv`. Os detalhes e as medições estão em `docs/relatorio_final.md`.

---

## 🔌 Rotas da API
Documentação interativa (Swagger): **http://127.0.0.1:8000/docs**

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Confirma que a API está online |
| GET | `/noticias` | Lista as notícias coletadas |
| POST | `/noticias` | Cadastra uma nova notícia |
| GET | `/llm/status` | Mostra se os dois modelos de IA estão carregados |
| POST | `/processar_texto` | Analisa o sentimento de um texto |
| GET | `/llm/contexto-preparado` | Monta um prompt simples com as notícias |
| POST | `/llm/resumo` | Gera o resumo inteligente de clima + notícias |

### Exemplo: `POST /llm/resumo`
Requisição:
```json
{"foco": "alertas", "dias_clima": 14}
```
A resposta traz o resumo, o tempo que o modelo levou, as contagens de notícias por sentimento, os dias de alerta por cidade e o prompt usado.

### Tratamento de erros
Todos os erros seguem o mesmo formato:
```json
{"erro": true, "status_code": 422, "mensagem": "Dados de entrada inválidos. Verifique os campos enviados."}
```

| Código | Quando acontece |
|---|---|
| 422 | Texto muito curto, campo faltando, foco ou período inválido |
| 503 | Modelo de IA não carregado ou dados de clima indisponíveis |
| 404 | Arquivo de notícias não encontrado ou rota inexistente |
| 500 | Erro inesperado no processamento |

---

## ✅ Testes
### Testes automáticos dos erros da API
Com a API ligada:
```powershell
python testar_erros.py
```
O script manda requisições com erro de propósito, compara o status recebido com o esperado e salva as respostas em `docs/evidencias/log_testes_erros.md`. Em 06/12/2026 o resultado foi 6 de 6 com o status esperado.

Para testar o erro 503 (modelo indisponível), ligue a API com um modelo que não existe:
```powershell
$env:MODELO_SENTIMENTO="modelo-inexistente/teste-503"
uvicorn api:app
```
Para voltar ao normal: `Remove-Item Env:MODELO_SENTIMENTO` e ligue a API de novo.

### Testes dos resumos
Cada resumo gerado pela página **Resumo com IA** fica registrado em `data/historico_resumos.csv`, com data, hora, foco, tempo e texto.

---

## 🩺 Problemas comuns
| Problema | O que fazer |
|---|---|
| Erro de "execução de scripts desabilitada" ao ativar o `.venv` | Rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e ative de novo |
| `streamlit` ou `uvicorn` "não é reconhecido" | O ambiente virtual não está ativo. Rode `.venv\Scripts\activate` e confira o `(.venv)` no começo da linha |
| A API demora para ligar | É normal na primeira vez (download) e em máquinas com pouca memória. Feche abas do navegador e espere as mensagens de "carregado com sucesso" |
| Aviso sobre "unauthenticated requests" e `HF_TOKEN` | Pode ignorar. Só avisa que o download da HuggingFace foi feito sem conta |
| Aviso `UserWarning` do `clima_service` sobre `round` | Pode ignorar, não afeta o resultado |
| A página de notícias ou de IA não mostra nada | Confira se a API está ligada no outro terminal |
| A porta 8000 ou 8501 já está em uso | Feche o terminal antigo que ainda está com a API ou o dashboard ligado |
| A coleta de notícias não abre o navegador | Instale o Google Chrome e confira a internet (o Selenium baixa o driver sozinho) |
| A coleta mostra "Fonte ignorada" | O robots.txt bloqueou ou não foi possível lê-lo. É o comportamento esperado da coleta ética |

---

## 🌐 Por que o projeto não está online
Escolhi deixar o projeto rodando só localmente. A API carrega **dois modelos de IA ao mesmo tempo na memória**. Pela quantidade de parâmetros, só os pesos em fp32 (o formato que uso na CPU) ocupam cerca de 3 GB: uns 1,1 GB do XLM-RoBERTa e uns 2 GB do Qwen2.5-0.5B. É uma conta estimada por mim (parâmetros × 4 bytes) e não inclui o Python, o PyTorch e o Streamlit.

Avaliei os dois serviços gratuitos mais conhecidos para esse tipo de aplicação:
- **Streamlit Community Cloud:** a documentação oficial informa um máximo de **2,7 GB de memória por app**. Os dois modelos passam desse limite.
- **Hugging Face Spaces:** a memória do CPU gratuito não seria o problema (16 GB), mas o Streamlit deixou de ser um SDK embutido e hoje só roda pelo template com **Docker**. Pela documentação atual, criar um Space com Docker em CPU exige plano pago. Eu decidi não usar Docker neste projeto e quis ficar só com soluções gratuitas.

Consultei essas páginas em 06/12/2026 e os limites podem mudar: [limites do Streamlit Community Cloud](https://docs.streamlit.io/streamlit-community-cloud/manage-your-app), [Streamlit no Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-sdks-streamlit) e [hardware e planos do Spaces](https://huggingface.co/docs/hub/spaces-overview).

Para o professor testar, deixei o passo a passo local acima, que funciona sem conta em nenhum serviço.

---

## 📄 Documentação
- [`docs/project_charter.md`](docs/project_charter.md) - problema de negócio, objetivo, arquitetura, metas e métricas medidas
- [`docs/data_summary_report.md`](docs/data_summary_report.md) - fontes, coleta e integração dos dados
- [`docs/crisp_dm.md`](docs/crisp_dm.md) - as seis fases do CRISP-DM e as iterações do projeto
- [`docs/escolha_modelo.md`](docs/escolha_modelo.md) - escolha do modelo de sentimento
- [`docs/relatorio_final.md`](docs/relatorio_final.md) - modelo de resumo, engenharia de prompt, testes e limitações
- [`docs/prints/`](docs/prints/) - prints do dashboard, da API e da coleta

---

Dados meteorológicos: [Open-Meteo.com](https://open-meteo.com/) (licença CC BY 4.0).