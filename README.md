# 🚚 Oráculo Logístico

Sistema completo para análise e otimização de operações de transporte rodoviário, integrando múltiplas APIs e fontes de dados.

**Oráculo Logístico** - Um agente de IA que atua como "CFO Artificial" da operação, fornecendo análise de viabilidade de frete em segundos.

## 📋 Funcionalidades

### 🎯 Funcionalidades Principais (MVP)

- **🔍 Análise de Viabilidade de Frete**: Analisa frete individual e retorna decisão clara (🟢 ACEITAR / 🟡 AVALIAR / 🔴 RECUSAR)
- **💰 Cálculo de Custo Operacional Detalhado**: Breakdown completo (combustível, pedágio, motorista, manutenção, depreciação, outros)
- **📋 Piso ANTT**: Calcula piso mínimo legal usando fórmula oficial
- **📊 Análise de Lote**: Processa múltiplas rotas de uma vez
- **💡 Preços Sugeridos**: Calcula preço mínimo, ideal e premium baseado em margem

### 🔧 Funcionalidades Técnicas

- **📊 Leitura de Planilhas**: Suporta Excel (.xlsx, .xls) e CSV para dados de transporte, veículos e entregas
- **🗺️ Google Maps Integration**: Calcula distâncias, rotas e tempos de viagem
- **💰 Calculadora ANTT Oficial**: Faz scraping da calculadora oficial da ANTT para obter valores reais do piso mínimo (com fallback para fórmula estática)
- **🚗 Consulta FIPE**: Consulta valores de veículos via API FIPE
- **📈 Análise e Benchmarks**: Gera análises comparativas e recomendações
- **📊 Visualizações**: Cria gráficos e relatórios detalhados
- **🤖 Análise com IA**: Suporta OpenAI (GPT-5.2), Anthropic (Claude Opus 4.5/Sonnet 4.5), Google (Gemini 3.0) e Ollama para insights inteligentes
- **🧠 Análise Inteligente de Benchmarks**: Sistema flexível que trata diferentes tipos de solicitações (custo, distância, veículo, rota, otimização, etc.)
- **👥 Sistema Multi-Agente CrewAI**: Agentes especializados trabalhando em equipe para análises complexas (Analista de Custos, Especialista em Rotas, Analista de Frota, Estrategista)
- **🧠 Orquestrador Inteligente de Frameworks**: Escolhe automaticamente o melhor framework (CrewAI, LangChain, análise direta, ou paralelo) baseado no tipo de tarefa

## 🚀 Instalação

### 1. Clone o repositório (se aplicável)

```bash
cd c:\Projetos\agents
```

### 2. Instale as dependências

```bash
pip install -r requirements.txt
```

### 3. Configure as variáveis de ambiente

Copie o arquivo de exemplo e configure suas chaves:

```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

Edite o arquivo `.env` e preencha suas chaves:

```env
# APIs (obrigatório)
GOOGLE_MAPS_API_KEY=sua_chave_google_maps_aqui

# Banco de Dados (opcional - para Fase 2)
DATABASE_URL=postgresql://usuario:senha@host:porta/database

# IA (opcional - escolha um provedor)
AI_PROVIDER=openai  # ou anthropic, gemini, ollama
OPENAI_API_KEY=sua_chave_openai_aqui
# ... outras configurações
```

**Importante**: 
- Você precisa de uma chave da API do Google Maps. Obtenha em: https://console.cloud.google.com/
- O arquivo `.env` já está configurado com suas chaves (não commite no Git!)

## 📁 Estrutura de Dados

### Planilha de Transporte (`data/transporte.xlsx`)

Colunas esperadas:
- `origem`: Endereço de origem
- `destino`: Endereço de destino
- `tipo_carga`: Tipo de carga (geral, fragil, perigosa, refrigerada, granel)
- `peso_kg`: Peso em quilogramas (opcional)
- `volume_m3`: Volume em metros cúbicos (opcional)
- `tipo_veiculo`: Tipo de veículo (truck, toco, bitruck, carreta, vuc, utilitario)

### Planilha de Veículos (`data/veiculos.xlsx`)

Colunas esperadas:
- `marca`: Marca do veículo
- `modelo`: Modelo do veículo
- `ano`: Ano do veículo
- `tipo`: Tipo (carros, motos, caminhoes)

### Planilha de Entregas (`data/entregas.xlsx`)

Colunas esperadas:
- `origem`: Endereço de origem
- `destino`: Endereço de destino
- `data_entrega`: Data da entrega
- `cliente`: Nome do cliente
- `valor`: Valor da entrega

## 🚀 API REST

### Iniciar Servidor API

```bash
# Instalar dependências
pip install -r requirements.txt

# Iniciar servidor
uvicorn api_server:app --reload --port 9999
```

A API estará disponível em: **http://localhost:9999**

- **Documentação Interativa**: http://localhost:9999/docs
- **ReDoc**: http://localhost:9999/redoc

### Endpoints Disponíveis

- `POST /api/v1/analyze-frete` - Análise de frete individual
- `POST /api/v1/calculate-custo` - Cálculo de custo operacional
- `POST /api/v1/piso-antt` - Consulta piso ANTT
- `POST /api/v1/analyze-batch` - Análise em lote
- `GET /api/v1/health` - Health check

**Veja o guia completo:** [GUIA_API.md](GUIA_API.md)

---

## 💻 Uso

### Processamento Completo

Processa todas as planilhas disponíveis na pasta `data/`:

```bash
python main.py process
```

Com opções:

```bash
python main.py process \
  --transporte data/transporte.xlsx \
  --veiculos data/veiculos.xlsx \
  --output resultados/ \
  --visualizations \
  --report
```

### Testes de Integração

#### Testar Google Maps

```bash
python main.py test-google-maps "São Paulo, SP" "Rio de Janeiro, RJ"
```

#### Testar FIPE

```bash
python main.py test-fipe "Volkswagen" "Gol" --ano 2020
```

#### Testar ANTT

```bash
python main.py test-antt 500 --veiculo truck --carga geral
```

#### Analisar Viabilidade de Frete

```bash
# Análise básica
python main.py analisar-frete "Limeira SP" "Goiânia GO" --veiculo carreta

# Com preço oferecido
python main.py analisar-frete "Limeira SP" "Goiânia GO" --veiculo carreta --preco 8000

# Com retorno garantido
python main.py analisar-frete "Limeira SP" "Goiânia GO" --veiculo carreta --preco 8000 --retorno

# Com distância informada (não usa Google Maps)
python main.py analisar-frete "Limeira SP" "Goiânia GO" --veiculo carreta --preco 8000 --distancia 953
```

#### Testar IA

```bash
# OpenAI (GPT-5.2)
python main.py test-ai "Analise os custos de transporte" --provider openai

# Anthropic (Claude Opus 4.5 ou Sonnet 4.5)
python main.py test-ai "Analise os custos de transporte" --provider anthropic

# Google Gemini 3.0
python main.py test-ai "Analise os custos de transporte" --provider gemini

# Ollama (local)
python main.py test-ai "Analise os custos de transporte" --provider ollama
```

#### Análise Inteligente de Benchmarks

```bash
# Análise de custos
python main.py analyze-benchmark custo

# Análise de distâncias
python main.py analyze-benchmark distancia

# Análise de veículos
python main.py analyze-benchmark veiculo

# Análise de rotas
python main.py analyze-benchmark rota

# Análise de otimização
python main.py analyze-benchmark otimizacao

# Análise comparativa
python main.py analyze-benchmark comparacao

# Análise customizada com IA
python main.py analyze-benchmark custom --query "Identifique as 3 principais oportunidades de economia"

# Análise com seleção automática de framework (recomendado)
python main.py analyze-benchmark completa

# Forçar uso de um framework específico
python main.py analyze-benchmark estrategia --framework crewai
python main.py analyze-benchmark custo --framework langchain
python main.py analyze-benchmark distancia --framework direct
python main.py analyze-benchmark multi_analise --framework parallel

# Comparar performance de diferentes frameworks
python main.py compare-frameworks custo
```

## 📊 Saídas

O sistema gera:

1. **Resultados JSON** (`output/results.json`): Dados completos em formato JSON
2. **Relatórios** (`reports/relatorio_*.txt`): Relatórios resumo em texto
3. **Visualizações** (`output/*.png`): Gráficos e análises visuais
4. **Planilhas Processadas** (`output/*.xlsx`): Dados processados em Excel

## 🔧 Estrutura do Projeto

```
Oraculo/
├── main.py                 # Interface CLI principal
├── api_server.py           # Servidor API REST (FastAPI)
├── api_models.py           # Modelos Pydantic para API
├── orchestrator.py         # Orquestrador principal
├── analise_viabilidade.py # Análise de viabilidade de frete
├── custo_operacional.py   # Cálculo de custo operacional
├── antt_calculator.py      # Calculadora ANTT
├── antt_scraper.py         # Scraper calculadora oficial ANTT
├── data_loader.py          # Leitor de planilhas
├── google_maps_client.py   # Cliente Google Maps
├── fipe_client.py          # Cliente API FIPE
├── analyzer.py             # Análise e visualizações
├── ai_analyzer.py          # Análise com IA
├── benchmark_analyzer.py   # Analisador de benchmarks
├── crew_analyzer.py        # Sistema multi-agente CrewAI
├── framework_orchestrator.py  # Orquestrador de frameworks
├── config.py               # Configurações
├── requirements.txt        # Dependências
├── test_api.py            # Testes da API
├── README.md              # Este arquivo
├── GUIA_API.md            # Guia da API REST
├── PLANO_INTEGRACAO_WEBUI.md  # Plano de integração
├── ANALISE_PRD.md         # Análise PRD vs Projeto
├── .env                   # Configurações (não commitado)
├── .env.example           # Template de configurações
├── data/                  # Planilhas de entrada
├── output/                # Resultados e visualizações
└── reports/               # Relatórios gerados
```

## 📈 Exemplo de Uso Programático

```python
from orchestrator import LogisticsOrchestrator
from data_loader import DataLoader
from pathlib import Path

# Inicializa
orchestrator = LogisticsOrchestrator()
data_loader = DataLoader(Path("data"))

# Carrega dados
transport_df = data_loader.load_transport_data()

# Processa
results = orchestrator.process_transport_data(transport_df)

# Acessa resultados
for result in results['results']:
    print(f"{result['origem']} → {result['destino']}: R$ {result['custo_total']:.2f}")
```

## 🎯 Benchmarks e Análises

O sistema gera automaticamente:

- **Estatísticas de Transporte**: Distâncias, custos, durações
- **Análise por Tipo de Veículo**: Comparação de custos
- **Recomendações**: Sugestões de otimização
- **Visualizações**: Gráficos de distribuição, comparações, etc.

### Tipos de Análise Disponíveis

O sistema suporta diferentes tipos de análise inteligente:

- **`custo`**: Análise detalhada de custos, identificação de oportunidades de economia
- **`distancia`**: Análise de distâncias, rotas mais longas/curtas
- **`veiculo`**: Análise de frota, utilização de veículos
- **`rota`**: Análise de rotas, origens/destinos mais frequentes
- **`otimizacao`**: Identificação de oportunidades de otimização
- **`comparacao`**: Comparação entre diferentes categorias
- **`tendencia`**: Análise de tendências e padrões
- **`recomendacao`**: Geração de recomendações inteligentes
- **`custom`**: Análise customizada usando IA com query personalizada

### Decisão Automática de Framework

O sistema escolhe automaticamente o melhor framework baseado no tipo de tarefa:

- **CrewAI**: Tarefas complexas que precisam de múltiplos agentes especializados
  - `completa`, `estrategia`, `otimizacao_complexa`, `plano_acao`
  
- **LangChain**: Tarefas que precisam de chains, memória ou RAG
  - `rag`, `memoria`, `chain`, `documentos`
  
- **Análise Direta**: Tarefas simples e rápidas
  - `custo`, `distancia`, `veiculo`, `rota`, `comparacao`, `tendencia`, `recomendacao`
  
- **Paralelo**: Múltiplas análises independentes
  - `multi_analise`, `batch`

Você pode forçar um framework específico ou deixar o sistema decidir automaticamente.

## ⚙️ Configurações Avançadas

Edite `config.py` ou use variáveis de ambiente:

- `MAX_WORKERS`: Número de workers para processamento paralelo
- `CACHE_TTL`: Tempo de vida do cache (segundos)
- `ENABLE_BENCHMARKS`: Habilitar/desabilitar benchmarks
- `ENABLE_VISUALIZATIONS`: Habilitar/desabilitar visualizações

## 🐛 Troubleshooting

### Erro: "GOOGLE_MAPS_API_KEY não configurada"

Configure a chave no arquivo `.env` ou como variável de ambiente.

### Erro ao ler planilhas

Verifique se:
- As colunas obrigatórias estão presentes
- O formato do arquivo é suportado (.xlsx, .xls, .csv)
- O arquivo não está corrompido

### Erro na API FIPE

A API FIPE é pública mas pode ter limitações de rate. O sistema usa cache para minimizar requisições.

## 📝 Notas

- A calculadora ANTT usa valores de referência. Para valores oficiais, consulte a ANTT.
- A API FIPE é gratuita mas pode ter limitações de uso.
- O Google Maps API tem limites de uso conforme seu plano.

## 🤝 Contribuindo

Este é um projeto em desenvolvimento. Sugestões e melhorias são bem-vindas!

## 📄 Licença

Este projeto é fornecido "como está" para uso interno.

---

**Desenvolvido para otimização de operações de logística e transporte**
