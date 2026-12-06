# CRISP-DM do projeto: Dashboard ODS 13 (Ação Contra a Mudança Global do Clima)

Este documento mostra como o projeto seguiu as seis fases do CRISP-DM e como cada entrega (TP1 a TP5 e o Assessment) voltou às fases anteriores para melhorar o que já existia. Os documentos do TDSP (Project Charter e Data Summary Report) ficam na mesma pasta `docs/`.

## 1. Entendimento do negócio

O problema que escolhi é que sinais de calor extremo e de emergência ambiental costumam ser percebidos tarde. A ideia do dashboard é juntar, em um lugar só, o clima das cidades e as manchetes sobre o tema, para que quem lê enxergue o risco mais cedo. O projeto se liga às metas 13.1 (resiliência a riscos climáticos) e 13.3 (educação e conscientização) da ODS 13.

Objetivos do projeto:
- mostrar o clima de 3 cidades (São Paulo, Rio de Janeiro e Curitiba) por período, com alertas;
- coletar manchetes de 2 fontes públicas e classificar o sentimento de cada uma;
- gerar um resumo em texto que junte clima e notícias;
- tudo rodando localmente, só com ferramentas gratuitas e de código aberto.

Os critérios de sucesso medidos estão no `project_charter.md`.

## 2. Entendimento dos dados

Usei duas origens de dados:
- **Clima:** API do Open-Meteo (sem chave, licença CC BY 4.0). Pego temperatura média e máxima, umidade média e precipitação, de 15 dias para 3 cidades, o que dá 45 linhas em `data/clima.csv`.
- **Notícias:** manchetes raspadas de 2 páginas públicas com Selenium e BeautifulSoup, salvas em `data/noticias.csv` (só o título, sem texto completo).

Na coleta do dia 06/12/2026 vieram 14 manchetes (4 de uma fonte e 10 da outra). A descrição das colunas e a qualidade dos dados estão no `data_summary_report.md`.

## 3. Preparação dos dados

- O `clima_service.py` baixa os dados, calcula os alertas e, se a internet falhar, usa o `data/clima.csv` guardado como reserva.
- Defini os limites de alerta: calor a partir de 32 °C e chuva a partir de 50 mm por dia. São limites meus para o projeto, não são oficiais.
- Na coleta, o `coleta_dados.py` calcula o tamanho do título e a quantidade de palavras, e limita a 10 notícias por fonte.
- Na página de upload, o arquivo enviado é validado: o dashboard mostra quantas linhas foram lidas, quantas são válidas e quantas foram descartadas.

## 4. Modelagem

Foram dois modelos locais, os dois rodando só na CPU:
- **Sentimento (XLM-RoBERTa):** o `avaliar_modelos.py` comparou 3 modelos de sentimento e a escolha está justificada no `escolha_modelo.md`. A API classifica cada manchete.
- **Resumo (Qwen2.5-0.5B-Instruct):** escolhi sumarização em vez de memória ou agentes. Não comparei modelos generativos, e isso aparece como limitação no relatório final.

A decisão mais importante da modelagem aconteceu no Assessment. Na primeira versão do resumo, o modelo inventou uma cidade que não estava nos dados e copiou manchetes. Por isso mudei o desenho: o código escreve os fatos (clima por cidade, dias de alerta e manchetes em alerta) e o modelo escreve só a interpretação. O prompt de cada foco (geral, alertas e notícias) usa um modelo de resposta com lacunas.

## 5. Avaliação

Tudo abaixo foi medido na minha máquina (i5-1235U, 8 GB de RAM, sem GPU):
- **Erros da API:** o `testar_erros.py` mandou 6 requisições (5 erradas de propósito e 1 válida) e a API respondeu o status esperado nas 6. O log completo está em `docs/evidencias/log_testes_erros.md`.
- **Cache:** o panorama de 14 notícias levou 1,6 s na primeira vez e 0,0 s na segunda.
- **Resumo, versão 1 para versão 2 (tempo):** geral de 76,9 s para 32,6 s, alertas de 74,7 s para 25,1 s e notícias de 64,3 s para 19,0 s.
- **Qualidade do resumo:** na versão 1 apareceram cidade inventada, trechos repetidos e temas genéricos. Na versão 2 os fatos passaram a vir sempre corretos, porque são escritos pelo código.
- **Dados de 06/12:** 14 notícias, 3 delas em Alerta, e 4 dias de calor, todos no Rio de Janeiro.

Limitações que continuam: o modelo de 0,5 bilhão de parâmetros escreve interpretações simples, a classificação de sentimento é feita só pelo título, e os limites de alerta não são oficiais.

## 6. Implantação

O projeto roda localmente, com a API em um terminal (`uvicorn api:app`) e o dashboard em outro (`streamlit run app.py`). As instruções passo a passo estão no `README.md`.

Não coloquei online porque a API carrega dois modelos de IA na CPU. O Streamlit Community Cloud limita a memória a 2,7 GB, e o Hugging Face Spaces exigiria Docker e plano pago. O detalhe está no README.

## Iterações

| Entrega | O que entrou | Fases revisitadas |
|---|---|---|
| TP1 e TP2 | Dashboard inicial | 1, 2 e 3 |
| TP3 | Várias páginas, Selenium, FastAPI, contexto para o LLM, Charter e Data Summary | 2, 3 e 6 |
| TP4 | Modelo de sentimento local, Response Models, tratamento de erros | 4 e 5 |
| TP5 | Clima real, resumo com Qwen, histórico dos resumos | 3, 4 e 5 |
| Assessment | Menu de navegação, cache e session_state, coleta ética, resumo com fatos escritos pelo código, documentação final | 3, 4, 5 e 6 |