# Data Summary Report - ODS 13 (versão final do Assessment)

## Fontes de Dados
1. **Notícias ambientais (web scraping):** dois portais públicos.
   - Agência Brasil - Meio Ambiente (`agenciabrasil.ebc.com.br/meio-ambiente`)
   - Ministério do Meio Ambiente e Mudança do Clima (`gov.br/mma/pt-br/noticias`)
2. **Clima real (API pública):** Open-Meteo (`api.open-meteo.com/v1/forecast`), gratuita para uso não comercial, sem chave. Os dados são liberados sob a licença CC BY 4.0 e o crédito aparece no rodapé da página de indicadores.
3. **Notícias enviadas pelo usuário:** cadastradas pelo dashboard ou pela API (`POST /noticias`).
4. **Arquivos CSV de clima enviados pelo usuário:** a página de upload recebe um CSV com as mesmas colunas do `clima.csv` (até 5 MB) e valida o conteúdo antes de usar.

## Como os dados foram coletados
### Notícias (`coleta_dados.py`)
- Antes de abrir cada fonte, o script lê o `robots.txt` do site. Se o caminho estiver liberado, a coleta segue. Se o robots.txt não existir (erro 404), a coleta também segue. Se o site responder com erro de servidor ou não for possível ler o arquivo, a fonte é ignorada.
- Se o robots.txt pedir um tempo de espera (Crawl-delay), o script espera esse tempo. Sem pedido, espera no mínimo 5 segundos entre uma fonte e outra.
- O **Selenium** (Chrome em modo headless) abre cada página, com limite de 30 segundos para carregar, e se identifica com o User-Agent `ProjetoAcademicoODS13/3.0`.
- O **BeautifulSoup** lê o HTML (`page_source`) e extrai os textos das tags `h2` e `h3`.
- Filtros: títulos entre 30 e 180 caracteres, sem repetição e sem textos de menu ou da agenda do ministro.
- Limite de 10 notícias por fonte. Se uma fonte falhar, a coleta continua nas outras.
- Só coleto os títulos de duas páginas públicas. Não há login nem dados pessoais.

### Clima (`clima_service.py`)
- Uma requisição por cidade (São Paulo, Rio de Janeiro e Curitiba), usando latitude e longitude.
- Variáveis diárias: temperatura média, temperatura máxima, umidade relativa média e chuva acumulada.
- O período é escolhido no dashboard (7 a 30 dias anteriores + o dia atual).
- Cada busca que dá certo é salva em `data/clima.csv`. Se a API falhar, o sistema usa esse arquivo e avisa na tela.

### Coleta de 06/12/2026 (base final do projeto)
- Agência Brasil: robots.txt liberou a página, pediu 10 s de espera (Crawl-delay) e foram coletadas 4 manchetes.
- Ministério do Meio Ambiente: robots.txt liberou a página, sem Crawl-delay (usei a pausa mínima de 5 s) e foram coletadas 10 manchetes.
- Total: 14 manchetes em `data/noticias.csv` e 45 linhas em `data/clima.csv` (3 cidades com 15 dias cada). Esta coleta substituiu a que eu tinha feito para o TP5, que continua guardada no repositório antigo (`Projeto_bloco`).

## Como os dados foram integrados e usados ao longo do projeto
1. **Coleta:** as notícias vão para `data/noticias.csv` e o clima para `data/clima.csv`.
2. **Acesso:** o dashboard não lê as notícias direto do arquivo; ele consulta a API (`GET /noticias`) e guarda a resposta em cache por 5 minutos. O clima é carregado pelo `clima_service.py`, que é usado tanto pela página de indicadores quanto pela API.
3. **Preparação:** o clima é resumido por cidade (médias, máxima e chuva total) e os dias acima dos limites viram alertas (`identificar_alertas`).
4. **Classificação:** cada notícia recebe um sentimento (Alerta, Neutro ou Positivo) do modelo XLM-RoBERTa. O resultado de cada título fica em cache por 1 hora.
5. **Prompt:** clima por cidade + dias de alerta + notícias com sentimento são organizados em um prompt.
6. **Resumo:** o código escreve as partes com fatos (clima por cidade, dias de alerta e manchetes em alerta) e o modelo Qwen2.5 escreve só a interpretação. A API devolve também as contagens usadas nos gráficos.
7. **Registro:** cada resumo gerado é salvo em `data/historico_resumos.csv`.

## Estrutura dos Conjuntos de Dados
### `data/noticias.csv`
- **Titulo:** manchete coletada (texto)
- **Tamanho_Titulo:** quantidade de caracteres (inteiro)
- **Qtd_Palavras:** quantidade de palavras (inteiro)
- **Fonte:** origem da notícia (texto)

### `data/clima.csv`
- **Data:** dia da medição (data)
- **Cidade:** São Paulo, Rio de Janeiro ou Curitiba (texto)
- **Temperatura:** temperatura média do dia, em °C (decimal)
- **Temp_Maxima:** temperatura máxima do dia, em °C (decimal)
- **Umidade:** umidade relativa média do dia, em % (decimal)
- **Chuva_mm:** chuva acumulada no dia, em mm (decimal)

### `data/avaliacao_modelos.csv` (TP4)
Comparação de três modelos de sentimento nas manchetes reais (DistilBERT, XLM-RoBERTa e mDeBERTa), com a classificação e a confiança de cada um.

### `data/historico_resumos.csv`
- **Data_Hora:** quando o resumo foi gerado
- **Foco:** geral, alertas ou noticias
- **Modelo:** modelo usado no resumo
- **Tempo_seg:** tempo que o modelo levou para escrever
- **Resumo:** texto gerado

O histórico guarda as duas versões do prompt: a do TP5, em que o modelo escrevia tudo, e a do assessment, em que o código escreve os fatos.

## Upload e exportação
- **Upload:** na página "Upload e Exportação" o usuário envia um CSV de dados climáticos, com as mesmas colunas do `data/clima.csv` e até 5 MB. Há um botão para baixar um arquivo modelo, só com o cabeçalho. Depois do envio, o dashboard mostra quantas linhas foram lidas, quantas são válidas e quantas foram descartadas, para o usuário saber o que entrou na análise.
- **Exportação:** a mesma página baixa em CSV os dados do sistema: o clima das 3 cidades (45 linhas) e as notícias coletadas (14 linhas). Um interruptor gera o arquivo para o Excel em português, com separador ponto e vírgula e decimal com vírgula, para as colunas não ficarem bagunçadas ao abrir.

## Aplicação com IA
- **Análise de sentimento:** classifica as notícias em Alerta, Neutro ou Positivo. Nas 14 manchetes coletadas em 06/12/2026, 3 foram classificadas como Alerta.
- **Sumarização com LLM:** gera um resumo com insights e recomendações a partir do clima real e das notícias classificadas, com três focos possíveis. No período de 14 dias analisado em 06/12/2026, o clima trouxe 4 dias de calor acima de 32 °C, todos no Rio de Janeiro. Os detalhes do modelo e do prompt estão em `docs/relatorio_final.md`.

## Observações sobre a Qualidade dos Dados
- O portal do Ministério publica algumas manchetes em inglês. Elas foram mantidas porque os dois modelos são multilíngues.
- A Agência Brasil retornou menos manchetes (4) que o Ministério (10) com o filtro de tags `h2` e `h3`.
- O conteúdo dos portais muda o tempo todo, então cada coleta traz manchetes diferentes e os contadores de sentimento mudam junto.
- O valor do dia atual no clima ainda é parcial, porque o dia não terminou.
- O Open-Meteo combina modelos meteorológicos; os valores são estimativas para o ponto da cidade, não a leitura de uma estação específica.
- A classificação de sentimento usa só o título da manchete, sem o texto da matéria.