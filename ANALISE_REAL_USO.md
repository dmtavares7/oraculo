# 🔍 Análise Real de Uso - Oráculo Logístico

**Data:** 2025-01-XX  
**Objetivo:** Identificar o que REALMENTE é usado vs overhead

---

## 📊 Endpoints da API (14 endpoints)

### ✅ Endpoints PRINCIPAIS (usados em produção)

| Endpoint | Usa | Status |
|----------|-----|--------|
| `/api/v1/analyze-frete` | `AnaliseViabilidade` | ✅ **USADO** |
| `/api/v1/calculate-custo` | `CustoOperacionalCalculator` | ✅ **USADO** |
| `/api/v1/piso-antt` | `ANTTCalculator` | ✅ **USADO** |
| `/api/v1/analyze-batch` | `AnaliseViabilidade` + `orchestrator.google_maps` | ✅ **USADO** (mas poderia não usar orchestrator) |
| `/api/v1/roteirizar` | `Roteirizador` | ✅ **USADO** |
| `/api/v1/precificar-rota` | `Precificador` | ✅ **USADO** |
| `/api/v1/comparar-frota-spot` | `Precificador` | ✅ **USADO** |
| `/api/v1/roteirizar-completo` | `RoteirizadorCompleto` | ✅ **USADO** (PRINCIPAL) |
| `/api/v1/interpretar-tabela` | `InterpretadorTabela` | ✅ **USADO** |
| `/api/v1/matriz-distancias` | `GoogleMapsClient` | ✅ **USADO** |

### ⚠️ Endpoints OPCIONAIS/EXPERIMENTAIS

| Endpoint | Usa | Status |
|----------|-----|--------|
| `/api/v1/calcular-com-agentes` | `OrquestradorAgentesCalculo` + `CrewAICalculoOrchestrator` | ⚠️ **OPCIONAL** (experimental) |
| `/api/v1/health` | `LogisticsOrchestrator` (só para verificar Google Maps) | ⚠️ **OVERHEAD** (poderia verificar direto) |

---

## 🔴 OVERHEAD IDENTIFICADO

### 1. **orchestrator.py (LogisticsOrchestrator)** - 513 linhas

**Usado por:**
- ❌ `/api/v1/health` - apenas para verificar `orchestrator.google_maps` (poderia criar direto)
- ❌ `/api/v1/analyze-batch` - apenas para pegar `orchestrator.google_maps` (poderia criar direto)
- ✅ `main.py` (CLI) - para processar dados de transporte

**Análise:**
- **513 linhas** de código
- Usa: `data_loader`, `google_maps_client`, `antt_calculator`, `fipe_client`, `ai_analyzer`, `benchmark_analyzer`, `crew_analyzer`, `framework_orchestrator`
- **NÃO é usado pelos endpoints principais** de roteirização/análise
- **Só é útil para CLI** (processamento de planilhas)

**Decisão:** 
- 🔴 **OVERHEAD para API** - pode ser movido para `cli/` ou removido da API
- ✅ **Útil para CLI** - manter apenas se CLI for usado

---

### 2. **framework_orchestrator.py** - 415 linhas

**Usado por:**
- ❌ `orchestrator.py` (que não é usado pela API principal)

**Análise:**
- **415 linhas** de código
- Escolhe entre CrewAI, LangChain, direct, parallel
- **NÃO é usado diretamente pela API**
- **Só é usado pelo orchestrator** (que não é usado pela API)

**Decisão:**
- 🔴 **OVERHEAD TOTAL** - pode ser removido ou movido para `cli/`

---

### 3. **agentes_calculo.py** - 596 linhas

**Usado por:**
- ⚠️ `/api/v1/calcular-com-agentes` (endpoint experimental/opcional)
- ⚠️ `agentes_crewai.py` (que não é usado pela API principal)

**Análise:**
- **596 linhas** de código
- Agentes especializados: determinístico, heurístico, algébrico, estatístico
- **Só é usado por endpoint experimental**

**Decisão:**
- 🟡 **OPCIONAL** - manter apenas se endpoint experimental for usado

---

### 4. **agentes_crewai.py** - ~320 linhas

**Usado por:**
- ⚠️ `/api/v1/calcular-com-agentes` (endpoint experimental/opcional)

**Análise:**
- Orquestração CrewAI para cálculos
- **Só é usado por endpoint experimental**

**Decisão:**
- 🟡 **OPCIONAL** - manter apenas se endpoint experimental for usado

---

### 5. **crew_analyzer.py** - ~350 linhas

**Usado por:**
- ❌ `orchestrator.py` (que não é usado pela API principal)
- ❌ `framework_orchestrator.py` (que não é usado pela API principal)

**Análise:**
- Sistema multi-agente CrewAI
- **NÃO é usado diretamente pela API**

**Decisão:**
- 🔴 **OVERHEAD TOTAL** - pode ser removido ou movido para `cli/`

---

### 6. **ai_analyzer.py** - ~200 linhas

**Usado por:**
- ❌ `orchestrator.py` (que não é usado pela API principal)

**Análise:**
- Analisador de IA genérico (OpenAI, Anthropic, Gemini, Ollama)
- **NÃO é usado diretamente pela API**

**Decisão:**
- 🔴 **OVERHEAD TOTAL** - pode ser removido ou movido para `cli/`

---

### 7. **analyzer.py** - ~270 linhas

**Usado por:**
- ✅ `main.py` (CLI) - para gerar visualizações e relatórios

**Análise:**
- Gera gráficos, relatórios, visualizações
- **Só é útil para CLI**

**Decisão:**
- 🟡 **CLI APENAS** - mover para `cli/` ou `utils/` (se CLI for usado)

---

### 8. **benchmark_analyzer.py** - ~500 linhas

**Usado por:**
- ❌ `orchestrator.py` (que não é usado pela API principal)
- ❌ `framework_orchestrator.py` (que não é usado pela API principal)

**Análise:**
- Analisador inteligente de benchmarks
- **NÃO é usado diretamente pela API**

**Decisão:**
- 🔴 **OVERHEAD TOTAL** - pode ser removido ou movido para `cli/`

---

### 9. **data_loader.py** - ~150 linhas

**Usado por:**
- ❌ `orchestrator.py` (que não é usado pela API principal)
- ✅ `main.py` (CLI) - para carregar planilhas

**Análise:**
- Carrega dados de planilhas (Excel, CSV)
- **Só é útil para CLI**

**Decisão:**
- 🟡 **CLI APENAS** - mover para `cli/` ou `utils/` (se CLI for usado)

---

### 10. **fipe_client.py** - ~150 linhas

**Usado por:**
- ❌ `orchestrator.py` (que não é usado pela API principal)
- ✅ `main.py` (CLI) - para consultar valores FIPE

**Análise:**
- Cliente FIPE para preços de veículos
- **Só é útil para CLI**

**Decisão:**
- 🟡 **CLI APENAS** - mover para `cli/` ou `integrations/` (se CLI for usado)

---

## ✅ Módulos REALMENTE Usados pela API

### Core (Lógica de Negócio)
- ✅ `roteirizador.py` - **USADO**
- ✅ `roteirizador_completo.py` - **USADO** (PRINCIPAL)
- ✅ `custo_operacional.py` - **USADO**
- ✅ `precificador.py` - **USADO**
- ✅ `analise_viabilidade.py` - **USADO**
- ✅ `avaliador_veiculo.py` - **USADO** (via roteirizador_completo)
- ✅ `interpretador_tabela.py` - **USADO**

### Integrations (APIs Externas)
- ✅ `google_maps_client.py` - **USADO**
- ✅ `geocoding.py` - **USADO**
- ✅ `antt_calculator.py` - **USADO**
- ✅ `antt_scraper.py` - **USADO** (via antt_calculator)
- ✅ `antt_tabelas.py` - **USADO** (via antt_calculator)

### API (Interface)
- ✅ `api_server.py` - **USADO** (PRINCIPAL)
- ✅ `api_models.py` - **USADO**
- ✅ `openwebui_tools.py` - **USADO**

### Utils
- ✅ `config.py` - **USADO** (por todos)

---

## 📊 Resumo: Overhead vs Valor

| Categoria | Linhas | Status | Ação |
|-----------|--------|--------|------|
| **Core (usado)** | ~2000 | ✅ VALOR | Manter |
| **Integrations (usado)** | ~1200 | ✅ VALOR | Manter |
| **API (usado)** | ~1100 | ✅ VALOR | Manter |
| **Utils/config** | ~200 | ✅ VALOR | Manter |
| **orchestrator.py** | 513 | 🔴 OVERHEAD | Mover para CLI ou remover |
| **framework_orchestrator.py** | 415 | 🔴 OVERHEAD | Mover para CLI ou remover |
| **agentes_calculo.py** | 596 | 🟡 OPCIONAL | Manter se endpoint experimental for usado |
| **agentes_crewai.py** | 320 | 🟡 OPCIONAL | Manter se endpoint experimental for usado |
| **crew_analyzer.py** | 350 | 🔴 OVERHEAD | Mover para CLI ou remover |
| **ai_analyzer.py** | 200 | 🔴 OVERHEAD | Mover para CLI ou remover |
| **benchmark_analyzer.py** | 500 | 🔴 OVERHEAD | Mover para CLI ou remover |
| **analyzer.py** | 270 | 🟡 CLI | Mover para CLI |
| **data_loader.py** | 150 | 🟡 CLI | Mover para CLI |
| **fipe_client.py** | 150 | 🟡 CLI | Mover para CLI |

**Total Overhead:** ~2.500 linhas de código não usadas pela API principal

---

## 🎯 Estrutura Proposta (Baseada em Uso Real)

```
Oraculo/
├── 📂 core/                    # Lógica de Negócio (USADO)
│   ├── roteirizador.py
│   ├── roteirizador_completo.py
│   ├── custo_operacional.py
│   ├── precificador.py
│   ├── analise_viabilidade.py
│   ├── avaliador_veiculo.py
│   └── interpretador_tabela.py
│
├── 📂 integrations/            # APIs Externas (USADO)
│   ├── google_maps_client.py
│   ├── geocoding.py
│   ├── antt_calculator.py
│   ├── antt_scraper.py
│   └── antt_tabelas.py
│
├── 📂 api/                     # Interface REST/Tools (USADO)
│   ├── api_server.py
│   ├── api_models.py
│   └── openwebui_tools.py
│
├── 📂 utils/                   # Utilitários (USADO)
│   └── config.py
│
├── 📂 cli/                     # CLI e Overhead (OPCIONAL)
│   ├── main.py
│   ├── orchestrator.py         # MOVER AQUI (não usado pela API)
│   ├── framework_orchestrator.py  # MOVER AQUI (não usado pela API)
│   ├── crew_analyzer.py        # MOVER AQUI (não usado pela API)
│   ├── ai_analyzer.py          # MOVER AQUI (não usado pela API)
│   ├── benchmark_analyzer.py   # MOVER AQUI (não usado pela API)
│   ├── analyzer.py             # MOVER AQUI (só CLI)
│   ├── data_loader.py          # MOVER AQUI (só CLI)
│   └── fipe_client.py          # MOVER AQUI (só CLI)
│
├── 📂 agents/                  # Agentes Experimentais (OPCIONAL)
│   ├── agentes_calculo.py      # Manter se endpoint experimental for usado
│   └── agentes_crewai.py       # Manter se endpoint experimental for usado
│
└── 📂 docs/                     # Documentação
    └── ...
```

---

## ✅ Recomendações

### 1. **Remover Overhead da API**
- Mover `orchestrator.py`, `framework_orchestrator.py`, `crew_analyzer.py`, `ai_analyzer.py`, `benchmark_analyzer.py` para `cli/`
- Isso reduzirá ~2.000 linhas de código não usado pela API

### 2. **Simplificar `/api/v1/health`**
- Não usar `LogisticsOrchestrator` apenas para verificar Google Maps
- Criar `GoogleMapsClient` diretamente

### 3. **Simplificar `/api/v1/analyze-batch`**
- Não usar `orchestrator.google_maps`
- Criar `GoogleMapsClient` diretamente

### 4. **Decidir sobre Endpoint Experimental**
- `/api/v1/calcular-com-agentes` - é usado? Se não, remover
- Se remover, também remover `agentes_calculo.py` e `agentes_crewai.py`

### 5. **Decidir sobre CLI**
- `main.py` é usado? Se não, mover tudo para `cli/` ou remover
- Se remover CLI, remover: `analyzer.py`, `data_loader.py`, `fipe_client.py`

---

## 🎯 Próximos Passos

1. **Validar uso real:**
   - CLI (`main.py`) é usado em produção?
   - Endpoint `/api/v1/calcular-com-agentes` é usado?
   
2. **Se CLI não for usado:**
   - Mover tudo para `cli/` ou remover completamente
   
3. **Se endpoint experimental não for usado:**
   - Remover `/api/v1/calcular-com-agentes`
   - Remover `agentes_calculo.py` e `agentes_crewai.py`

4. **Reorganizar baseado em uso real:**
   - Manter apenas o que é usado pela API principal
   - Mover overhead para `cli/` ou remover

---

**Última Atualização:** 2025-01-XX  
**Status:** Análise Completa - Aguardando Decisão sobre CLI e Endpoint Experimental

