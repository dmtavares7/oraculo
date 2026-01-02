# 🏗️ Arquitetura do Oráculo Logístico

**Versão:** 1.0.0  
**Data:** 2025-01-XX  
**Status:** Documentação da Arquitetura Atual

---

## 📋 Índice

1. [Visão Geral](#visão-geral)
2. [Estrutura de Diretórios](#estrutura-de-diretórios)
3. [Camadas da Aplicação](#camadas-da-aplicação)
4. [Responsabilidades por Módulo](#responsabilidades-por-módulo)
5. [Fluxo de Dados](#fluxo-de-dados)
6. [Orquestração de Tools](#orquestração-de-tools)

---

## 🎯 Visão Geral

O Oráculo Logístico é um sistema de análise e otimização logística composto por:

- **API REST (FastAPI)**: Backend principal que expõe endpoints
- **Tools (Open WebUI)**: Interface de ferramentas para o LLM
- **Módulos de Negócio**: Lógica especializada (roteirização, custos, ANTT, etc.)
- **Integrações Externas**: Google Maps, ANTT, FIPE

---

## 📁 Estrutura de Diretórios

```
Oraculo/
├── 📂 core/                    # Módulos Core (Lógica de Negócio)
│   ├── roteirizador.py         # Algoritmos de roteirização (NN, 2-opt)
│   ├── roteirizador_completo.py # Roteirização + Custos + ANTT (integração)
│   ├── custo_operacional.py     # Cálculo de custos operacionais
│   ├── precificador.py          # Precificação e comparação frota/spot
│   ├── analise_viabilidade.py   # Análise de viabilidade de rotas
│   ├── avaliador_veiculo.py    # Avaliação de adequação de veículos
│   └── interpretador_tabela.py # Interpretação de tabelas de entregas
│
├── 📂 integrations/            # Integrações Externas
│   ├── google_maps_client.py   # Cliente Google Maps API
│   ├── geocoding.py            # Serviço de geocodificação
│   ├── antt_calculator.py      # Calculadora de piso ANTT
│   ├── antt_scraper.py         # Scraper do site oficial ANTT
│   ├── antt_tabelas.py         # Tabelas ANTT (fallback local)
│   └── fipe_client.py          # Cliente FIPE (preços de veículos)
│
├── 📂 api/                     # API e Interface
│   ├── api_server.py           # Servidor FastAPI principal
│   ├── api_models.py          # Modelos Pydantic (requests/responses)
│   └── openwebui_tools.py     # Tools para Open WebUI (wrapper HTTP)
│
├── 📂 agents/                  # Agentes e Orquestradores
│   ├── orchestrator.py         # Orquestrador principal (LogisticsOrchestrator)
│   ├── agentes_calculo.py     # Agentes especializados em cálculos
│   ├── agentes_crewai.py      # Orquestração CrewAI (multi-agente)
│   ├── crew_analyzer.py       # Analisador CrewAI
│   ├── framework_orchestrator.py # Orquestrador de frameworks (CrewAI/LangChain)
│   └── ai_analyzer.py         # Analisador de IA genérico
│
├── 📂 utils/                   # Utilitários
│   ├── config.py              # Configurações do sistema
│   ├── data_loader.py         # Carregador de dados
│   ├── benchmark_analyzer.py  # Analisador de benchmarks
│   └── analyzer.py            # Analisador genérico
│
├── 📂 docs/                    # Documentação
│   ├── ARQUITETURA.md         # Este arquivo
│   ├── SYSTEM_PROMPT_ORACULO.md # Prompt do sistema para LLM
│   └── README.md              # Documentação principal
│
├── 📂 data/                    # Dados
├── 📂 logs/                    # Logs
├── 📂 output/                  # Saídas
├── 📂 reports/                 # Relatórios
├── 📂 temp/                    # Arquivos temporários
│
├── main.py                     # Script principal (CLI)
├── requirements.txt            # Dependências Python
└── .env                        # Variáveis de ambiente (não versionado)
```

---

## 🏛️ Camadas da Aplicação

### 1. **Camada de Interface (API/Tools)**
- **Responsável por**: Receber requisições, validar dados, formatar respostas
- **Arquivos**: `api/api_server.py`, `api/openwebui_tools.py`
- **Dependências**: Usa módulos `core/` e `integrations/`

### 2. **Camada de Negócio (Core)**
- **Responsável por**: Lógica de negócio, algoritmos, cálculos
- **Arquivos**: `core/*.py`
- **Dependências**: Usa `integrations/` para dados externos

### 3. **Camada de Integração**
- **Responsável por**: Comunicação com APIs externas, scraping, cache
- **Arquivos**: `integrations/*.py`
- **Dependências**: Nenhuma (camada mais baixa)

### 4. **Camada de Orquestração (Agents)**
- **Responsável por**: Coordenar múltiplos agentes, escolher frameworks
- **Arquivos**: `agents/*.py`
- **Dependências**: Usa `core/` e `integrations/`

---

## 🔧 Responsabilidades por Módulo

### 📦 Core (Lógica de Negócio)

| Módulo | Responsabilidade | "Dono" |
|--------|------------------|--------|
| `roteirizador.py` | Algoritmos de otimização de rotas (Nearest Neighbor, 2-opt) | **Roteirização** |
| `roteirizador_completo.py` | Integração completa: rota + custos + ANTT + budget | **Roteirização** |
| `custo_operacional.py` | Cálculo detalhado de custos operacionais | **Custos** |
| `precificador.py` | Precificação e comparação frota própria vs spot | **Precificação** |
| `analise_viabilidade.py` | Análise de viabilidade de rotas individuais e em lote | **Análise** |
| `avaliador_veiculo.py` | Avaliação de adequação de veículos e ocupação | **Veículos** |
| `interpretador_tabela.py` | Extração automática de pontos de entrega de tabelas | **Dados** |

### 🔌 Integrations (APIs Externas)

| Módulo | Responsabilidade | "Dono" |
|--------|------------------|--------|
| `google_maps_client.py` | Cliente Google Maps (Directions, Distance Matrix, Geocoding) | **Google Maps** |
| `geocoding.py` | Serviço de geocodificação e cálculo Haversine | **Geocodificação** |
| `antt_calculator.py` | Calculadora de piso ANTT (com fallback) | **ANTT** |
| `antt_scraper.py` | Scraper do site oficial ANTT | **ANTT** |
| `antt_tabelas.py` | Tabelas ANTT locais (Resolução 6.067/2025) | **ANTT** |
| `fipe_client.py` | Cliente FIPE para preços de veículos | **FIPE** |

### 🌐 API (Interface)

| Módulo | Responsabilidade | "Dono" |
|--------|------------------|--------|
| `api_server.py` | Servidor FastAPI, endpoints REST | **API** |
| `api_models.py` | Modelos Pydantic (validação de dados) | **API** |
| `openwebui_tools.py` | Wrapper HTTP para tools do Open WebUI | **Tools** |

### 🤖 Agents (Orquestração)

| Módulo | Responsabilidade | "Dono" |
|--------|------------------|--------|
| `orchestrator.py` | Orquestrador principal (LogisticsOrchestrator) | **Orquestração** |
| `agentes_calculo.py` | Agentes especializados em cálculos | **Agentes** |
| `agentes_crewai.py` | Orquestração CrewAI (multi-agente) | **CrewAI** |
| `framework_orchestrator.py` | Escolha inteligente de framework | **Frameworks** |

---

## 🔄 Fluxo de Dados

### Fluxo 1: Roteirização Completa (via Open WebUI)

```
Usuário (Open WebUI)
    ↓
LLM (Gemini) - Lê SYSTEM_PROMPT_ORACULO.md
    ↓
openwebui_tools.py::roteirizar_paradas()
    ↓ (HTTP POST)
api_server.py::/api/v1/roteirizar-completo
    ↓
roteirizador_completo.py::RoteirizadorCompleto
    ├─→ roteirizador.py::Roteirizador (otimização)
    ├─→ geocoding.py::GeocodingService (coordenadas)
    ├─→ google_maps_client.py::GoogleMapsClient (validação)
    ├─→ custo_operacional.py::CustoOperacionalCalculator (custos)
    ├─→ antt_calculator.py::ANTTCalculator (piso ANTT)
    └─→ avaliador_veiculo.py::AvaliadorVeiculo (ocupação)
    ↓
Resposta formatada → LLM → Usuário
```

### Fluxo 2: Análise em Lote

```
Usuário (Open WebUI)
    ↓
LLM
    ↓
openwebui_tools.py::analisar_lote_rotas()
    ↓ (HTTP POST)
api_server.py::/api/v1/analyze-batch
    ↓
analise_viabilidade.py::AnaliseViabilidade
    ├─→ Para cada rota:
    │   ├─→ custo_operacional.py
    │   ├─→ antt_calculator.py
    │   └─→ precificador.py
    └─→ Gera insights agregados
    ↓
Resposta formatada → LLM → Usuário
```

---

## 🎯 Orquestração de Tools

### Quem Decide Qual Tool Chamar?

**Resposta**: O **LLM (Gemini)** é o orquestrador principal, guiado pelo `SYSTEM_PROMPT_ORACULO.md`.

### Fluxo de Decisão

```
1. Usuário faz pergunta
   ↓
2. LLM lê SYSTEM_PROMPT_ORACULO.md
   ↓
3. LLM identifica intenção:
   - "Roteirizar múltiplas paradas" → roteirizar_paradas()
   - "Tabela com endereços" → interpretar_tabela_entregas() → roteirizar_paradas()
   - "Análise de viabilidade" → analisar_frete() ou analisar_lote_rotas()
   ↓
4. LLM chama tool apropriada via Open WebUI
   ↓
5. Tool faz requisição HTTP para api_server.py
   ↓
6. API executa lógica de negócio
   ↓
7. Resposta retorna ao LLM
   ↓
8. LLM formata resposta final para usuário
```

### Problema Atual

**"A caixa de ferramentas parece sem dono"** porque:

1. ❌ `openwebui_tools.py` é apenas um **wrapper HTTP** - não tem lógica própria
2. ❌ Não há um **orquestrador explícito** que decide a sequência de tools
3. ❌ O LLM decide tudo baseado apenas no prompt (pode ser inconsistente)
4. ❌ Falta documentação clara de **quando usar cada tool**

### Solução Proposta

1. ✅ **Criar `tools_orchestrator.py`**: Orquestrador explícito que decide qual tool chamar
2. ✅ **Documentar claramente** responsabilidades de cada módulo (este arquivo)
3. ✅ **Estruturar em pastas** para melhor organização
4. ✅ **Versionar mudanças** em CHANGELOG.md

---

## 📝 Regras de "Propriedade"

### Quem Pode Modificar Cada Módulo?

| Módulo | Pode Modificar | Precisa Revisar |
|--------|----------------|-----------------|
| `core/roteirizador.py` | Time de Roteirização | Time de API |
| `core/custo_operacional.py` | Time de Custos | Time de API |
| `integrations/antt_calculator.py` | Time de ANTT | Time de Core |
| `api/api_server.py` | Time de API | Todos (afeta todos) |
| `api/openwebui_tools.py` | Time de Tools | Time de API |
| `agents/orchestrator.py` | Time de Orquestração | Todos |

### Princípios

1. **Separação de Responsabilidades**: Cada módulo tem um propósito claro
2. **Dependências Unidirecionais**: Core não depende de API, API depende de Core
3. **Testabilidade**: Cada módulo pode ser testado independentemente
4. **Documentação**: Cada módulo deve ter docstring explicando sua responsabilidade

---

## 🔄 Próximos Passos

1. [ ] **Reorganizar estrutura de pastas** conforme este documento
2. [ ] **Criar `tools_orchestrator.py`** para orquestração explícita
3. [ ] **Documentar cada módulo** com docstrings completas
4. [ ] **Criar testes unitários** para cada módulo core
5. [ ] **Versionar mudanças** em CHANGELOG.md

---

**Última Atualização**: 2025-01-XX  
**Mantido por**: Time de Arquitetura

