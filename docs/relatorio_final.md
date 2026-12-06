# Relatório Final - Dashboard ODS 13 (versão final do Assessment)

Este relatório fecha o ciclo do projeto no modelo TDSP. Ele descreve a solução final, explica a escolha do modelo de resumo e da engenharia de prompt, mostra como cada etapa contribui para o problema de negócio e registra o que medi e o que ainda é limitação.

## 1. Resumo da Solução
O Dashboard ODS 13 junta dados climáticos reais de três capitais (São Paulo, Rio de Janeiro e Curitiba) com notícias ambientais coletadas de portais públicos. Dois modelos de IA rodam na minha própria máquina, sem nuvem:
- um **classificador** que marca cada notícia como Alerta, Neutro ou Positivo;
- um **modelo generativo** que lê os dados e escreve um resumo com os principais pontos e recomendações.

O dashboard tem um menu lateral com Home e cinco páginas: indicadores climáticos, notícias e raspagem, upload e exportação, análise com IA e resumo com IA. O usuário escolhe o foco do resumo e recebe a resposta na hora, junto com gráficos e o prompt usado.

## 2. Ciclo de Ciência de Dados aplicado
| Etapa TDSP / CRISP-DM | O que foi feito | Arquivos |
|---|---|---|
| Entendimento do negócio | Problema, público e metas mensuráveis definidos no Project Charter | `docs/project_charter.md` |
| Aquisição e entendimento dos dados | Web scraping das notícias (com robots.txt) e API Open-Meteo para o clima | `coleta_dados.py`, `clima_service.py`, `docs/data_summary_report.md` |
| Preparação | Filtros nos títulos, médias por cidade, dias de alerta, validação do arquivo enviado | `coleta_dados.py`, `clima_service.py`, `pages/3_📥_Upload_e_Exportacao.py` |
| Modelagem | Classificador de sentimento (TP4) e modelo de resumo com prompt (TP5 e assessment) | `llm_service.py`, `resumo_service.py` |
| Avaliação | Comparação de 3 classificadores nas manchetes reais; testes de erro da API; tempos do resumo; histórico dos resumos | `avaliar_modelos.py`, `testar_erros.py`, `data/historico_resumos.csv` |
| Implantação | API FastAPI + dashboard Streamlit rodando localmente | `api.py`, `app.py`, `pages/` |

A relação completa das fases do CRISP-DM com as entregas está em `docs/crisp_dm.md`.

## 3. Modelo de Resumo
### Modelo escolhido
`Qwen/Qwen2.5-0.5B-Instruct`, da HuggingFace.

### Critérios da escolha
- **Desempenho:** é um modelo de instrução (feito para seguir pedidos), multilíngue e com suporte a português. Mesmo pequeno, consegue organizar os dados em tópicos e seguir um formato pedido.
- **Custo computacional local:** tem cerca de 0,5 bilhão de parâmetros (download de aproximadamente 1 GB). Roda só na CPU e cabe na memória junto com o classificador do TP4, numa máquina com 8 GB de RAM e sem GPU (Intel Core i5-1235U).
- **Acessibilidade:** é gratuito, de licença aberta (Apache 2.0) e não precisa de chave nem de internet depois do primeiro download. Isso garante que a apresentação funciona mesmo sem conexão e sem custo.

### Por que não outras opções
- **APIs online (ChatGPT, Gemini etc.):** dariam textos melhores, mas exigem chave, têm limite de uso e dependem de internet. Também mudaria a decisão do TP4 de manter a IA local.
- **Modelos maiores (1,5B ou mais):** ficariam lentos demais na CPU e disputariam a memória com o navegador e o classificador. Não cheguei a testar um modelo maior, então isso é uma expectativa e não uma medição.
- **PTT5 de resumo (avaliado no TP4):** licença não comercial e lento; além disso, ele só resume, não segue instruções de foco.

### Por que sumarização (Opção 2 do enunciado)
Comparei as três opções propostas. A **memória conversacional** deixaria cada resposta mais lenta conforme o histórico cresce, e modelos pequenos inventam informação com facilidade numa conversa livre. O **agente inteligente** precisaria de um modelo grande para decidir quais ferramentas usar. A **sumarização** aproveita tudo o que o projeto já tinha (a rota de contexto do TP3, o classificador do TP4 e o clima real), usa um prompt único e previsível e é a mais fácil de testar com exemplos reais.

## 4. Engenharia de Prompt
O prompt é montado em `resumo_service.py` e tem duas partes.

**Mensagem de sistema (fixa):**
- **Papel:** analista de clima e sustentabilidade que apoia gestores públicos, ONGs e voluntários no ODS 13.
- **Regras:** usar somente os dados fornecidos, não inventar números nem fatos, responder em português do Brasil de forma curta e direta.

**Mensagem do usuário (montada com os dados do momento):**
1. **DADOS CLIMÁTICOS REAIS:** uma linha por cidade com temperatura média e máxima, umidade e chuva acumulada.
2. **DIAS DE ALERTA:** lista dos dias que passaram dos limites.
3. **NOTÍCIAS:** cada título com o sentimento dado pelo classificador entre colchetes, por exemplo `[Alerta]`.
4. **TAREFA:** um modelo de resposta com lacunas `<...>` para preencher, que muda conforme o foco escolhido.

### Primeiro ajuste (TP5)
Na primeira versão, a tarefa era uma instrução aberta ("faça até 3 tópicos sobre o clima...") e vinha antes dos dados. O resumo saiu genérico, sem citar nenhum número ou cidade, e levou cerca de 88 s. Mudei três coisas:
- troquei a instrução aberta por um **modelo de resposta com lacunas**, que modelos pequenos seguem melhor;
- coloquei a **tarefa depois dos dados**, para o formato pedido ser a última coisa que o modelo lê;
- reduzi o limite de resposta de **300 para 220 tokens**, para diminuir o tempo na CPU.

Depois desse ajuste, o foco geral passou a citar a temperatura máxima e a chuva de cada cidade e as notícias com o sentimento, e o tempo caiu para cerca de 76 s.

### Segundo ajuste (assessment): o código escreve os fatos
Ao testar de novo com os dados de 06/12, a versão do TP5 ainda errava quando o modelo precisava escrever fatos. Ele inventou a cidade "Belo Horizonte", que não existe no projeto, repetiu "chuva a partir de 50 mm" sem haver alerta de chuva e copiou manchetes inteiras em vez de agrupar por tema. Um modelo de 0,5B copia e organiza bem, mas não é confiável para decidir o que é fato.

Por isso dividi o trabalho entre o código e o modelo:
- o **código** escreve as partes com fatos: o clima por cidade, os dias de alerta com data, cidade e valor, e as manchetes em alerta;
- o **modelo** escreve só a interpretação: dois assuntos e duas recomendações no foco geral, três ações preventivas no foco alertas e três temas no foco notícias.

O texto final de cada foco é montado em `completar_resumo`, que junta as partes do código com a resposta do modelo (por exemplo, "Riscos climáticos", "Notícias em alerta" e "Ações preventivas" no foco alertas). Também passei a limitar o prompt a no máximo 20 notícias e 10 linhas de alerta, e o foco alertas recebe só os dias de alerta e as notícias marcadas como Alerta, o que deixa o prompt mais curto. O limite de resposta virou um teto por foco: 200 tokens no geral e 160 em alertas e notícias. Como o modelo escreve menos, o resumo parou de ser cortado no meio.

### Outras decisões
- **Dados resumidos em vez de tabelas inteiras:** o modelo é pequeno, então mandar médias por cidade deixa o prompt curto e evita confusão.
- **Sentimento junto de cada notícia:** o resultado de um modelo vira entrada do outro, e o resumo consegue destacar o que é risco.
- **Regra de não inventar dados:** reduz o risco de o modelo criar números que não existem.
- **Geração sem sorteio (`do_sample=False`) e `repetition_penalty=1.1`:** o mesmo prompt gera o mesmo texto, o que facilita testar e comparar, e a penalidade diminui as repetições.
- **Prompt visível no dashboard:** qualquer pessoa pode conferir exatamente o que foi enviado ao modelo.

## 5. Integração
- **Rota:** `POST /llm/resumo` (corpo: `foco` = geral, alertas ou noticias; `dias_clima` = 7 a 30).
- **Resposta (Response Model `RespostaResumo`):** foco, modelo, resumo, tempo de processamento, total de notícias, notícias por sentimento, dias de alerta no clima, alertas por cidade e o prompt usado.
- **Erros:** 503 se o modelo de resumo não carregou ou se não há dados de clima; 404 se não existe o CSV de notícias; 422 para foco ou período inválidos; 500 para falha inesperada na geração.
- **Carregamento:** os dois modelos são carregados uma vez quando a API liga (`lifespan`), como no TP4.
- **Página:** `pages/5_Resumo_com_IA.py` mostra o resumo, métricas, gráfico de notícias por sentimento, gráfico de dias de alerta por cidade, o prompt e o histórico.
- **Uso local:** a API e o dashboard rodam em dois terminais na mesma máquina. O passo a passo está no `README.md`.

## 6. Testes e Evidências
Todas as medições abaixo foram feitas na minha máquina (Intel Core i5-1235U, 8 GB de RAM, sem GPU, modelos em CPU com fp32).

- **Erros da API:** `testar_erros.py` manda 6 requisições (5 com erro de propósito e 1 válida). Na entrega do TP5 rodei com o modelo carregado e sem o modelo. Em 06/12/2026 repeti com o modelo carregado e deu 6 de 6 com o status esperado. O log completo fica em `docs/evidencias/log_testes_erros.md`.
- **Cache (06/12):** o panorama de 14 notícias levou 1,6 s na primeira vez e 0,0 s na segunda.
- **Coleta ética (06/12):** o `coleta_dados.py` leu o robots.txt das duas fontes e as duas estavam liberadas. A Agência Brasil pediu 10 s de espera (Crawl-delay) e o Ministério usou a pausa mínima de 5 s. Foram coletadas 4 + 10 = 14 manchetes.
- **Resumos (06/12), mesmos dados nas duas versões:**

| Foco | Versão 1 (modelo escreve tudo) | Versão 2 (código escreve os fatos) | Redução |
|---|---|---|---|
| Geral | 76,9 s | 32,6 s | 58% |
| Alertas | 74,7 s | 25,1 s | 66% |
| Notícias | 64,3 s | 19,0 s | 70% |

Esses tempos são só do modelo escrevendo o texto. Não incluem a classificação das notícias nem a busca do clima. Cada execução, com data, hora, foco, tempo e texto gerado, está registrada em `data/historico_resumos.csv`, que guarda as duas versões.

- **Conferência dos dados:** no foco alertas da versão 2, os 4 dias de calor do Rio de Janeiro citados no resumo (23/11, 24/11, 25/11 e 02/12) bateram com a tabela "Alertas do Período" da página de indicadores. Das 14 notícias, 3 estavam em Alerta.
- **Compatibilidade:** `pip check` sem conflitos com as versões fixadas no `requirements.txt` (Python 3.14.6, Windows). Rodei de novo em 06/12/2026.
- **Prints:** as telas do dashboard, do Swagger e dos terminais estão em `docs/prints/`.

## 7. Insights gerados e impacto (ESG e ODS 13)
Com os dados de 06/12/2026, o painel mostrou 4 dias de calor acima de 32 °C, todos no Rio de Janeiro, e 3 manchetes classificadas como Alerta entre as 14 coletadas. O resumo junta esses dois lados numa leitura só, o que antes exigia abrir vários sites e cruzar a informação manualmente.

- **ODS 13.1 (resiliência a riscos climáticos):** os alertas de calor e chuva ajudam a antecipar ações, como avisos à população e atenção a grupos vulneráveis.
- **ODS 13.3 (conscientização):** o resumo em linguagem simples deixa a informação acessível para quem não é especialista.
- **ESG - Ambiental:** monitoramento contínuo de clima e de notícias ambientais.
- **ESG - Governança:** fontes públicas, coleta que respeita o robots.txt, prompt visível e histórico dos resumos dão transparência e permitem auditar o que a IA respondeu.

## 8. Limitações
- **Tamanho do modelo:** o modelo de resumo tem 0,5 bilhão de parâmetros. Na versão do TP5, ele usava os números reais de cada cidade, mas repetia o mesmo valor de chuva para duas cidades, marcava como Alerta notícias que o classificador tinha dado como Positivo, repetia os títulos em vez de agrupar por temas e chegava a inventar uma cidade. Por isso passei os fatos para o código.
- **Interpretação ainda fraca:** na versão final os fatos saem corretos, mas a interpretação do modelo continua simples. As recomendações ficam genéricas, o foco geral fala quase só de fumaça, o terceiro tema do foco notícias sai vago e aparecem pequenos erros de português. Um modelo maior ou uma API online resolveria, com o custo de mais memória, mais tempo ou dependência de internet. Não testei nenhum modelo maior.
- **Tempo de resposta:** na minha máquina, só na CPU, o resumo leva de 19 a 33 s na versão final, contra 64 a 77 s na versão anterior. Esse tempo não inclui a classificação das notícias nem a busca do clima, e em um computador com menos memória ou com muitas abas abertas ele pode ser bem maior.
- **Só títulos:** o resumo e a classificação usam o título da notícia, não o texto completo da matéria.
- **Limites de alerta:** os valores de 32 °C e 50 mm são referências que defini para o projeto, não são limites oficiais.
- **Medições de uma coleta só:** os números deste relatório vêm de uma única coleta e de uma única máquina, em 06/12/2026. Os portais mudam as manchetes o tempo todo, então outra coleta traz contagens diferentes.
- **Sem comparação entre modelos generativos:** escolhi o Qwen2.5-0.5B pelos critérios da seção 3 e não comparei com outros modelos de resumo.
- **Fora do ar:** o projeto não está online. Ele precisa de dois modelos de IA na memória ao mesmo tempo, o que passa do limite de memória do Streamlit Community Cloud (2,7 GB), e o Hugging Face Spaces exigiria Docker e plano pago. A explicação está no README.