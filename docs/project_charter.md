# Project Charter - Dashboard ODS 13 (versão final do Assessment)

## Problema de Negócio
Gestores públicos locais, ONGs e voluntários que atuam com clima e meio ambiente precisam acompanhar dois tipos de informação ao mesmo tempo: o que está acontecendo com o clima nas cidades (calor, chuva, umidade) e o que está sendo noticiado sobre meio ambiente. Hoje essas informações estão espalhadas em sites diferentes, em formatos diferentes, e ler tudo toma tempo. O resultado é que sinais importantes (uma onda de calor, uma notícia de emergência ambiental) demoram a ser percebidos.

## Objetivo
Entregar um painel simples que junta dados climáticos reais e notícias ambientais, classifica as notícias automaticamente e usa um modelo de linguagem para transformar tudo isso em um resumo curto, com os principais pontos e recomendações práticas ligadas ao **ODS 13 (Ação Contra a Mudança Global do Clima)**.

## Público-alvo
- Gestores municipais e equipes de defesa civil
- ONGs e coletivos ambientais
- Voluntários e estudantes que acompanham o tema

## Como os dados, a IA e a engenharia de prompt resolvem o problema
| Etapa do ciclo | O que faço no projeto | Por que ajuda no problema |
|---|---|---|
| Coleta | Notícias por web scraping (Selenium + BeautifulSoup), respeitando o robots.txt de cada portal, e clima real pela API Open-Meteo | Reúne num lugar só informações que estavam espalhadas, sem sobrecarregar os sites |
| Preparação | Limpeza dos títulos, médias por cidade e identificação de dias de alerta (calor a partir de 32 °C ou chuva a partir de 50 mm) | Transforma dados brutos em indicadores fáceis de ler |
| Modelagem 1 | Classificação de sentimento das notícias com XLM-RoBERTa (Alerta, Neutro, Positivo) | Separa automaticamente o que é risco do que é informativo |
| Modelagem 2 | Resumo com o modelo generativo Qwen2.5 0.5B, a partir de um prompt montado com os dados | Entrega a leitura pronta, em linguagem natural, em vez de tabelas soltas |
| Apresentação | Dashboard Streamlit com menu lateral, gráficos interativos em Plotly, filtros, upload e download de arquivos e a página de resumo | O usuário escolhe o foco e recebe a resposta na hora |

A **engenharia de prompt** é o que liga os dados ao modelo. O prompt tem três partes: o papel do modelo (analista de clima que apoia gestores do ODS 13), as regras (usar só os dados enviados, não inventar números, responder em português de forma curta) e a tarefa, que muda conforme o foco que o usuário escolhe (panorama geral, riscos e alertas ou só notícias) e traz um modelo de resposta para o modelo preencher. Assim o mesmo modelo atende pedidos diferentes sem precisar de treinamento.

Nos testes do assessment vi que um modelo de 0,5 bilhão de parâmetros erra quando precisa escrever fatos: na primeira versão ele inventou uma cidade que não existia nos dados. Por isso dividi o trabalho. O **código escreve os fatos** (clima por cidade, dias de alerta com data e valor, manchetes em alerta) e o **modelo escreve só a interpretação** (temas, recomendações e ações preventivas).

## Relevância para Ciência de Dados, ESG e ODS
- O projeto passa por todo o ciclo de Ciência de Dados: coleta, preparação, modelagem, avaliação e apresentação.
- Na dimensão **Ambiental (E)** do ESG, apoia o monitoramento de riscos climáticos e de notícias sobre desmatamento, queimadas e políticas ambientais.
- Na dimensão **Governança (G)**, dá transparência: as fontes são públicas, a coleta respeita as regras dos sites, o prompt enviado ao modelo aparece na tela e cada resumo gerado fica registrado em histórico.
- Está ligado às metas do ODS 13, principalmente à 13.1 (resiliência a riscos climáticos) e à 13.3 (educação e conscientização sobre mudança do clima).

## Arquitetura da Solução
- **Interface:** Streamlit multipáginas, com menu lateral feito em `app.py` (`st.navigation`) e as páginas na pasta `pages/`. As páginas consomem a API, usam cache (`st.cache_data`) e guardam filtros e resultados no `st.session_state`.
- **Coleta:** `coleta_dados.py` (notícias, com consulta ao robots.txt, pausa entre as fontes e limite por fonte) e `clima_service.py` (Open-Meteo, com cópia de segurança em `data/clima.csv`).
- **API:** FastAPI v3.0.0 com Response Models, Swagger em `/docs` e erros padronizados em JSON (422, 503, 404 e 500).
- **IA local (sem nuvem e sem custo):**
  - `llm_service.py`: classificador de sentimento `cardiffnlp/twitter-xlm-roberta-base-sentiment`
  - `resumo_service.py`: modelo generativo `Qwen/Qwen2.5-0.5B-Instruct` e montagem do prompt
- **Testes e evidências:** `testar_erros.py` e a pasta `docs/evidencias/`.

## Metas e Métricas de Sucesso
Todos os resultados abaixo foram medidos por mim, rodando o projeto na minha máquina (Intel Core i5-1235U, 8 GB de RAM, sem GPU) em 06/12/2026.

| Meta | Como medi | Alvo | Resultado em 06/12/2026 |
|---|---|---|---|
| Cobrir o clima das cidades escolhidas | Conferi as cidades com dados no `clima.csv` e na página de exportação | 3 cidades | 3 de 3 cidades (São Paulo, Rio de Janeiro e Curitiba), com 45 linhas no `clima.csv` (15 dias por cidade) |
| Coletar manchetes de portais públicos | Contei as linhas do `noticias.csv` depois de rodar `coleta_dados.py` | 2 fontes, até 10 manchetes por fonte | 2 fontes, 14 manchetes (4 da Agência Brasil e 10 do Ministério do Meio Ambiente) |
| Coletar de forma ética | Li as mensagens do `coleta_dados.py` no terminal | robots.txt consultado antes de cada fonte e pausa respeitada | 2 de 2 fontes consultadas e liberadas; a Agência Brasil pediu 10 s de espera (Crawl-delay) e o Ministério usou a pausa mínima de 5 s |
| Identificar dias de alerta no clima | Comparei os dias citados no resumo com a tabela "Alertas do Período" da página de indicadores | todos os dias acima de 32 °C ou 50 mm aparecem | 4 dias de calor, todos no Rio de Janeiro (23/11, 24/11, 25/11 e 02/12), iguais nas duas telas |
| Classificar todas as notícias | Cliquei em "Analisar todas as notícias" na página de análise | 100% das manchetes com sentimento | 14 de 14 classificadas; 3 em Alerta |
| Gerar o resumo em tempo aceitável na CPU | Li o tempo do modelo no histórico de resumos | até 60 s por resumo | Versão 1: de 64,3 s a 76,9 s (não atendeu). Versão 2: geral 32,6 s, alertas 25,1 s e notícias 19,0 s (atendeu) |
|