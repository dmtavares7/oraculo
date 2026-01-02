# 📁 Estrutura de Pastas - Oráculo Logístico

**Versão:** 1.0.0  
**Data:** 2025-01-XX  
**Status:** Análise Completa e Regras de Organização

---

## 🔍 Análise REAL dos Arquivos (Baseada em Uso)

> **⚠️ IMPORTANTE:** Esta análise foi feita verificando **realmente** quais arquivos são importados e usados pelos endpoints da API.  
> Consulte `ANALISE_REAL_USO.md` e `DECISOES_ARQUITETURA.md` para detalhes completos.

### ✅ Arquivos Críticos (USADOS pela API Principal)

| Arquivo | Uso | Prioridade | Categoria |
|---------|-----|------------|-----------|
| `api_server.py` | ✅ Endpoint principal | 🔴 CRÍTICO | API |
| `api_models.py` | ✅ Validação de dados | 🔴 CRÍTICO | API |
| `openwebui_tools.py` | ✅ Tools Open WebUI | 🔴 CRÍTICO | API |
| `roteirizador.py` | ✅ Algoritmos de roteirização | 🔴 CRÍTICO | Core |
| `roteirizador_completo.py` | ✅ Integração completa | 🔴 CRÍTICO | Core |
| `custo_operacional.py` | ✅ Cálculo de custos | 🔴 CRÍTICO | Core |
| `precificador.py` | ✅ Precificação | 🔴 CRÍTICO | Core |
| `analise_viabilidade.py` | ✅ Análise de viabilidade | 🔴 CRÍTICO | Core |
| `avaliador_veiculo.py` | ✅ Avaliação de veículos | 🔴 CRÍTICO | Core |
| `interpretador_tabela.py` | ✅ Interpretação de tabelas | 🔴 CRÍTICO | Core |
| `google_maps_client.py` | ✅ Cliente Google Maps | 🔴 CRÍTICO | Integrations |
| `geocoding.py` | ✅ Geocodificação | 🔴 CRÍTICO | Integrations |
| `antt_calculator.py` | ✅ Calculadora ANTT | 🔴 CRÍTICO | Integrations |
| `antt_scraper.py` | ✅ Scraper ANTT | 🔴 CRÍTICO | Integrations |
| `antt_tabelas.py` | ✅ Tabelas ANTT | 🔴 CRÍTICO | Integrations |
| `config.py` | ✅ Configurações | 🔴 CRÍTICO | Utils |

### 🔴 Arquivos OVERHEAD (NÃO Usados pela API Principal)

| Arquivo | Uso Real | Linhas | Ação |
|---------|----------|--------|------|
| `orchestrator.py` | ❌ Só usado para pegar `google_maps_client` (overhead) | 513 | 🔴 Mover para `cli/` ou remover |
| `framework_orchestrator.py` | ❌ Só usado pelo orchestrator (não usado pela API) | 415 | 🔴 Mover para `cli/` ou remover |
| `crew_analyzer.py` | ❌ Só usado pelo orchestrator (não usado pela API) | 350 | 🔴 Mover para `cli/` ou remover |
| `benchmark_analyzer.py` | ❌ Só usado pelo orchestrator (não usado pela API) | 500 | 🔴 Mover para `cli/` ou remover |
| `ai_analyzer.py` | ❌ Só usado pelo orchestrator (não usado pela API) | 200 | 🔴 Mover para `cli/` ou remover |
| `analyzer.py` | ⚠️ Só usado pelo CLI (visualizações) | 270 | 🟡 Mover para `cli/` |
| `data_loader.py` | ⚠️ Só usado pelo CLI | 150 | 🟡 Mover para `cli/` |
| `fipe_client.py` | ⚠️ Só usado pelo CLI | 150 | 🟡 Mover para `cli/` |
| `main.py` | ⚠️ CLI apenas | 549 | 🟡 Mover para `cli/` |

**Total Overhead:** ~2.548 linhas de código não usadas pela API principal

### 🟡 Arquivos Experimentais (Endpoint Opcional)

| Arquivo | Uso Real | Linhas | Ação |
|---------|----------|--------|------|
| `agentes_calculo.py` | ⚠️ Só usado por `/api/v1/calcular-com-agentes` (experimental) | 596 | 🟡 Manter se endpoint for usado |
| `agentes_crewai.py` | ⚠️ Só usado por `/api/v1/calcular-com-agentes` (experimental) | 320 | 🟡 Manter se endpoint for usado |

**Nota:** Se o endpoint `/api/v1/calcular-com-agentes` não for usado, estes arquivos podem ser removidos.

---

## 📂 Estrutura de Pastas Proposta

```
Oraculo/
│
├── 📂 core/                          # Lógica de Negócio (CRÍTICO)
│   ├── __init__.py
│   ├── roteirizador.py               # Algoritmos de otimização (NN, 2-opt)
│   ├── roteirizador_completo.py      # Integração completa (rota + custos + ANTT)
│   ├── custo_operacional.py          # Cálculo detalhado de custos
│   ├── precificador.py               # Precificação e comparação frota/spot
│   ├── analise_viabilidade.py       # Análise de viabilidade de rotas
│   ├── avaliador_veiculo.py         # Avaliação de adequação de veículos
│   └── interpretador_tabela.py      # Extração automática de pontos de entrega
│
├── 📂 integrations/                  # APIs Externas (CRÍTICO)
│   ├── __init__.py
│   ├── google_maps_client.py        # Cliente Google Maps API
│   ├── geocoding.py                 # Serviço de geocodificação + Haversine
│   ├── antt_calculator.py           # Calculadora de piso ANTT (com fallback)
│   ├── antt_scraper.py              # Scraper do site oficial ANTT
│   ├── antt_tabelas.py              # Tabelas ANTT locais (Resolução 6.067/2025)
│   └── fipe_client.py               # Cliente FIPE (opcional - CLI apenas)
│
├── 📂 api/                           # Interface REST/Tools (CRÍTICO)
│   ├── __init__.py
│   ├── api_server.py                # Servidor FastAPI principal
│   ├── api_models.py                # Modelos Pydantic (validação)
│   └── openwebui_tools.py           # Tools para Open WebUI (wrapper HTTP)
│
├── 📂 cli/                           # CLI e Overhead (OPCIONAL)
│   ├── __init__.py
│   ├── main.py                       # CLI principal
│   ├── orchestrator.py              # 🔴 MOVER (não usado pela API - só para pegar google_maps)
│   ├── framework_orchestrator.py    # 🔴 MOVER (não usado pela API)
│   ├── crew_analyzer.py             # 🔴 MOVER (não usado pela API)
│   ├── ai_analyzer.py               # 🔴 MOVER (não usado pela API)
│   ├── benchmark_analyzer.py        # 🔴 MOVER (não usado pela API)
│   ├── analyzer.py                  # 🔴 MOVER (só CLI - visualizações)
│   ├── data_loader.py               # 🔴 MOVER (só CLI)
│   └── fipe_client.py               # 🔴 MOVER (só CLI)
│
├── 📂 agents/                        # Agentes Experimentais (OPCIONAL)
│   ├── __init__.py
│   ├── agentes_calculo.py           # 🟡 Manter se endpoint experimental for usado
│   └── agentes_crewai.py            # 🟡 Manter se endpoint experimental for usado
│
├── 📂 utils/                         # Utilitários (CRÍTICO + OPCIONAL)
│   ├── __init__.py
│   ├── config.py                    # Configurações do sistema (CRÍTICO)
│   ├── data_loader.py              # Carregador de dados (CLI apenas)
│   ├── benchmark_analyzer.py       # Analisador de benchmarks (CLI + orchestrator)
│   └── analyzer.py                 # Analisador genérico (CLI apenas - visualizações)
│
├── 📂 cli/                           # Interface CLI (OPCIONAL)
│   ├── __init__.py
│   └── main.py                      # Script principal CLI (typer)
│
├── 📂 docs/                          # Documentação
│   ├── __init__.py
│   ├── SYSTEM_PROMPT_ORACULO.md    # Prompt do sistema para LLM
│   ├── ARQUITETURA.md               # Documentação de arquitetura
│   ├── CHANGELOG.md                 # Changelog
│   ├── ESTRUTURA_PASTAS.md          # Este arquivo
│   └── PLANO_REORGANIZACAO.md       # Plano de reorganização
│
├── 📂 data/                          # Dados (não versionado)
├── 📂 logs/                          # Logs (não versionado)
├── 📂 output/                        # Saídas (não versionado)
├── 📂 reports/                       # Relatórios (não versionado)
├── 📂 temp/                          # Arquivos temporários (não versionado)
│
├── README.md                         # Documentação principal
├── requirements.txt                  # Dependências Python
├── .env                              # Variáveis de ambiente (não versionado)
├── .env.example                      # Exemplo de variáveis de ambiente
├── INICIAR_API.bat                   # Script Windows para iniciar API
└── INICIAR_API.ps1                   # Script PowerShell para iniciar API
```

---

## 🎯 Regras de Organização

### 1. **Core/** - Lógica de Negócio
**Dono:** Time de Negócio  
**Responsabilidade:** Algoritmos, cálculos, análises  
**Regras:**
- ✅ NÃO deve importar de `api/` ou `agents/`
- ✅ Pode importar de `integrations/` e `utils/`
- ✅ Deve ser testável independentemente
- ✅ Cada módulo tem responsabilidade única e clara

### 2. **Integrations/** - APIs Externas
**Dono:** Time de Integrações  
**Responsabilidade:** Comunicação com APIs externas, scraping, cache  
**Regras:**
- ✅ NÃO deve importar de `core/`, `api/` ou `agents/`
- ✅ Pode importar apenas de `utils/` (config)
- ✅ Deve ter tratamento de erros robusto
- ✅ Deve usar cache quando possível

### 3. **API/** - Interface REST/Tools
**Dono:** Time de API  
**Responsabilidade:** Endpoints REST, validação, formatação  
**Regras:**
- ✅ Pode importar de `core/`, `integrations/`, `agents/`, `utils/`
- ✅ NÃO deve conter lógica de negócio complexa
- ✅ Deve apenas orquestrar chamadas aos módulos `core/`
- ✅ Validação via Pydantic (`api_models.py`)

### 4. **CLI/** - Interface de Linha de Comando e Overhead
**Dono:** Time de DevOps  
**Responsabilidade:** Scripts CLI, processamento de planilhas, overhead não usado pela API  
**Regras:**
- ✅ Opcional - sistema funciona sem CLI
- ✅ Pode importar de qualquer módulo
- ✅ Contém código não usado pela API principal
- ⚠️ **Decisão necessária:** CLI é usado? Se não, remover completamente

### 5. **Agents/** - Agentes Experimentais
**Dono:** Time de IA  
**Responsabilidade:** Agentes especializados (experimental)  
**Regras:**
- ✅ Opcional - só usado por endpoint experimental
- ✅ Pode importar de `core/`, `integrations/`, `utils/`
- ⚠️ **Decisão necessária:** Endpoint `/api/v1/calcular-com-agentes` é usado? Se não, remover

### 6. **Utils/** - Utilitários
**Dono:** Time de Infra  
**Responsabilidade:** Configurações (crítico)  
**Regras:**
- ✅ `config.py` é CRÍTICO (usado por todos)
- ✅ NÃO deve importar de `core/`, `api/`, `agents/`, `cli/`

---

## 📊 Mapa de Dependências

```
┌─────────────┐
│    API/     │ ← Usa tudo abaixo
└──────┬──────┘
       │
       ├─→ Core/ ← Usa Integrations/ e Utils/
       │    │
       │    └─→ Integrations/ ← Usa Utils/ (config)
       │
       ├─→ Agents/ ← Usa Core/, Integrations/, Utils/
       │
       └─→ Utils/ ← Base (config é usado por todos)

CLI/ → Pode usar tudo (independente)
```

---

## 🔄 Fluxo de Imports Após Reorganização

### Exemplo 1: `api/api_server.py`

```python
# ANTES
from roteirizador import Roteirizador
from custo_operacional import CustoOperacionalCalculator
from antt_calculator import ANTTCalculator
from orchestrator import LogisticsOrchestrator

# DEPOIS
from core.roteirizador import Roteirizador
from core.custo_operacional import CustoOperacionalCalculator
from integrations.antt_calculator import ANTTCalculator
from agents.orchestrator import LogisticsOrchestrator
```

### Exemplo 2: `core/roteirizador_completo.py`

```python
# ANTES
from roteirizador import Roteirizador
from custo_operacional import CustoOperacionalCalculator
from antt_calculator import ANTTCalculator
from geocoding import GeocodingService
from google_maps_client import GoogleMapsClient

# DEPOIS
from core.roteirizador import Roteirizador
from core.custo_operacional import CustoOperacionalCalculator
from integrations.antt_calculator import ANTTCalculator
from integrations.geocoding import GeocodingService
from integrations.google_maps_client import GoogleMapsClient
```

### Exemplo 3: `cli/orchestrator.py` (se CLI for mantido)

```python
# ANTES
from config import settings
from data_loader import DataLoader
from google_maps_client import GoogleMapsClient
from antt_calculator import ANTTCalculator

# DEPOIS
from utils.config import settings
from cli.data_loader import DataLoader  # Se CLI for mantido
from integrations.google_maps_client import GoogleMapsClient
from integrations.antt_calculator import ANTTCalculator
```

### ⚠️ IMPORTANTE: Correções Necessárias em `api_server.py`

**Problema:** `api_server.py` usa `orchestrator` apenas para pegar `google_maps_client` (overhead).

**Correção 1: `get_roteirizador()`**
```python
# ANTES (linha 357-382)
orchestrator = get_orchestrator()  # ❌ Overhead
_roteirizador = Roteirizador(google_maps_client=orchestrator.google_maps, ...)

# DEPOIS
from config import settings
from google_maps_client import GoogleMapsClient
api_key = settings.GOOGLE_MAPS_API_KEY
google_maps = GoogleMapsClient(api_key=api_key, cache_ttl=3600)
_roteirizador = Roteirizador(google_maps_client=google_maps, ...)
```

**Correção 2: `/api/v1/analyze-batch` (linha 560-581)**
```python
# ANTES
orchestrator = get_orchestrator()  # ❌ Overhead
resultado = analisador.analisar_lote(google_maps_client=orchestrator.google_maps)

# DEPOIS
from config import settings
from google_maps_client import GoogleMapsClient
api_key = settings.GOOGLE_MAPS_API_KEY
google_maps = GoogleMapsClient(api_key=api_key, cache_ttl=3600)
resultado = analisador.analisar_lote(google_maps_client=google_maps)
```

**Correção 3: `/api/v1/health` (linha 408-429)**
```python
# ANTES
orchestrator = get_orchestrator()  # ❌ Overhead
"google_maps": orchestrator.google_maps is not None

# DEPOIS
from config import settings
"google_maps": settings.GOOGLE_MAPS_API_KEY is not None
```

---

## ✅ Checklist de Validação

### Antes de Mover Arquivos:

- [ ] **Corrigir `api_server.py`** - remover dependência de `orchestrator` (3 lugares)
- [ ] **Decidir sobre CLI** - é usado? Se não, remover completamente
- [ ] **Decidir sobre endpoint experimental** - `/api/v1/calcular-com-agentes` é usado?
- [ ] Todos os imports foram atualizados
- [ ] `__init__.py` criado em cada pasta
- [ ] `api_server.py` funciona (testar endpoints principais)
- [ ] `openwebui_tools.py` funciona (testar tools)
- [ ] Nenhum import circular
- [ ] Documentação atualizada

---

## 🚀 Próximos Passos

### Fase 1: Correções Críticas (FAZER PRIMEIRO)

1. **Corrigir `api_server.py`** - remover dependência de `orchestrator` em 3 lugares
   - `get_roteirizador()` - criar `GoogleMapsClient` diretamente
   - `/api/v1/analyze-batch` - criar `GoogleMapsClient` diretamente  
   - `/api/v1/health` - verificar `settings.GOOGLE_MAPS_API_KEY` diretamente
2. **Testar API** - garantir que tudo funciona sem `orchestrator`
3. **Remover import** de `orchestrator` de `api_server.py`

### Fase 2: Decisões

1. **CLI é usado?** Se não, remover `main.py` e arquivos relacionados
2. **Endpoint experimental é usado?** Se não, remover `/api/v1/calcular-com-agentes` e arquivos relacionados

### Fase 3: Reorganização

1. **Revisar esta estrutura** com o time
2. **Criar pastas** conforme estrutura
3. **Mover arquivos** um por um, testando após cada movimento
4. **Atualizar imports** sistematicamente
5. **Testar tudo** antes de commit
6. **Atualizar documentação**

---

**Última Atualização:** 2025-01-XX  
**Mantido por:** Time de Arquitetura

