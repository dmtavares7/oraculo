# 📦 Plano de Reorganização - Oráculo Logístico

**Data:** 2025-01-XX  
**Objetivo:** Organizar a "caixa de ferramentas" com donos claros e estrutura definida

> **⚠️ IMPORTANTE:** Este plano foi atualizado após análise completa dos arquivos.  
> Consulte `ESTRUTURA_PASTAS.md` para ver a análise detalhada e regras de organização.

---

## 🎯 Problema Identificado

### Situação Atual

1. ❌ **Arquivos sem organização clara**: 27 arquivos Python na raiz, sem estrutura de pastas
2. ❌ **Falta de "dono" das tools**: `openwebui_tools.py` é apenas wrapper HTTP, sem lógica própria
3. ❌ **Arquivos valiosos se perdendo**: Mudanças não são documentadas, não há versionamento claro
4. ❌ **Responsabilidades confusas**: Módulos fazem coisas similares sem clareza de propósito
5. ❌ **Dependências não explícitas**: Difícil entender o que depende de quê

### Impacto

- 🔴 **Manutenção difícil**: Não se sabe onde fazer mudanças
- 🔴 **Risco de regressão**: Mudanças em um módulo afetam outros sem aviso
- 🔴 **Onboarding lento**: Novos desenvolvedores não entendem a estrutura
- 🔴 **Perda de conhecimento**: Arquivos valiosos se perdem em atualizações

---

## ✅ Solução Proposta

### 1. Estrutura de Pastas Clara

```
Oraculo/
├── 📂 core/              # Lógica de negócio (dono: Time de Core)
├── 📂 integrations/       # APIs externas (dono: Time de Integrações)
├── 📂 api/               # Interface REST/Tools (dono: Time de API)
├── 📂 agents/            # Orquestradores e agentes (dono: Time de IA)
├── 📂 utils/             # Utilitários (dono: Time de Infra)
└── 📂 docs/              # Documentação (dono: Todos)
```

### 2. Documentação de Responsabilidades

- ✅ **ARQUITETURA.md**: Visão geral e responsabilidades
- ✅ **CHANGELOG.md**: Versionamento de mudanças
- ✅ **PLANO_REORGANIZACAO.md**: Este arquivo

### 3. "Donos" Claros por Módulo

Cada módulo tem um "dono" responsável:

| Categoria | Dono | Responsabilidade |
|-----------|------|------------------|
| **Core** | Time de Negócio | Lógica de roteirização, custos, análise |
| **Integrations** | Time de Integrações | APIs externas (Google Maps, ANTT, FIPE) |
| **API** | Time de API | Endpoints REST e tools do Open WebUI |
| **Agents** | Time de IA | Orquestradores e agentes especializados |

---

## 📋 Mapeamento de Arquivos

### Arquivos Core → `core/`

| Arquivo Atual | Novo Local | Responsabilidade |
|---------------|-----------|------------------|
| `roteirizador.py` | `core/roteirizador.py` | Algoritmos de otimização |
| `roteirizador_completo.py` | `core/roteirizador_completo.py` | Integração completa |
| `custo_operacional.py` | `core/custo_operacional.py` | Cálculo de custos |
| `precificador.py` | `core/precificador.py` | Precificação |
| `analise_viabilidade.py` | `core/analise_viabilidade.py` | Análise de viabilidade |
| `avaliador_veiculo.py` | `core/avaliador_veiculo.py` | Avaliação de veículos |
| `interpretador_tabela.py` | `core/interpretador_tabela.py` | Interpretação de tabelas |

### Arquivos Integrations → `integrations/`

| Arquivo Atual | Novo Local | Responsabilidade |
|---------------|-----------|------------------|
| `google_maps_client.py` | `integrations/google_maps_client.py` | Cliente Google Maps |
| `geocoding.py` | `integrations/geocoding.py` | Geocodificação |
| `antt_calculator.py` | `integrations/antt_calculator.py` | Calculadora ANTT |
| `antt_scraper.py` | `integrations/antt_scraper.py` | Scraper ANTT |
| `antt_tabelas.py` | `integrations/antt_tabelas.py` | Tabelas ANTT |
| `fipe_client.py` | `integrations/fipe_client.py` | Cliente FIPE |

### Arquivos API → `api/`

| Arquivo Atual | Novo Local | Responsabilidade |
|---------------|-----------|------------------|
| `api_server.py` | `api/api_server.py` | Servidor FastAPI |
| `api_models.py` | `api/api_models.py` | Modelos Pydantic |
| `openwebui_tools.py` | `api/openwebui_tools.py` | Tools Open WebUI |

### Arquivos Agents → `agents/`

| Arquivo Atual | Novo Local | Responsabilidade |
|---------------|-----------|------------------|
| `orchestrator.py` | `agents/orchestrator.py` | Orquestrador principal |
| `agentes_calculo.py` | `agents/agentes_calculo.py` | Agentes de cálculo |
| `agentes_crewai.py` | `agents/agentes_crewai.py` | Orquestração CrewAI |
| `crew_analyzer.py` | `agents/crew_analyzer.py` | Analisador CrewAI |
| `framework_orchestrator.py` | `agents/framework_orchestrator.py` | Orquestrador de frameworks |
| `ai_analyzer.py` | `agents/ai_analyzer.py` | Analisador de IA |

### Arquivos Utils → `utils/`

| Arquivo Atual | Novo Local | Responsabilidade |
|---------------|-----------|------------------|
| `config.py` | `utils/config.py` | Configurações |
| `data_loader.py` | `utils/data_loader.py` | Carregador de dados |
| `benchmark_analyzer.py` | `utils/benchmark_analyzer.py` | Analisador de benchmarks |
| `analyzer.py` | `utils/analyzer.py` | Analisador genérico |

### Arquivos Docs → `docs/`

| Arquivo Atual | Novo Local | Responsabilidade |
|---------------|-----------|------------------|
| `SYSTEM_PROMPT_ORACULO.md` | `docs/SYSTEM_PROMPT_ORACULO.md` | Prompt do sistema |
| `ARQUITETURA.md` | `docs/ARQUITETURA.md` | Documentação de arquitetura |
| `CHANGELOG.md` | `docs/CHANGELOG.md` | Changelog |
| `README.md` | `README.md` (raiz) | Documentação principal |

---

## 🔧 Script de Migração

### Passo 1: Criar Estrutura de Pastas

```bash
# Windows PowerShell
cd C:\Projetos\Oraculo
mkdir core, integrations, api, agents, utils, docs
```

### Passo 2: Criar Estrutura de Pastas

```powershell
# Windows PowerShell
cd C:\Projetos\Oraculo
New-Item -ItemType Directory -Force -Path core, integrations, api, agents, utils, cli, docs
```

### Passo 3: Mover Arquivos

```powershell
# Core (Lógica de Negócio - CRÍTICO)
Move-Item roteirizador.py core/
Move-Item roteirizador_completo.py core/
Move-Item custo_operacional.py core/
Move-Item precificador.py core/
Move-Item analise_viabilidade.py core/
Move-Item avaliador_veiculo.py core/
Move-Item interpretador_tabela.py core/

# Integrations (APIs Externas - CRÍTICO)
Move-Item google_maps_client.py integrations/
Move-Item geocoding.py integrations/
Move-Item antt_calculator.py integrations/
Move-Item antt_scraper.py integrations/
Move-Item antt_tabelas.py integrations/
Move-Item fipe_client.py integrations/  # Opcional (CLI apenas)

# API (Interface REST/Tools - CRÍTICO)
Move-Item api_server.py api/
Move-Item api_models.py api/
Move-Item openwebui_tools.py api/

# Agents (Orquestradores - OPCIONAL)
Move-Item orchestrator.py agents/
Move-Item agentes_calculo.py agents/
Move-Item agentes_crewai.py agents/
Move-Item crew_analyzer.py agents/
Move-Item framework_orchestrator.py agents/
Move-Item ai_analyzer.py agents/

# Utils (Utilitários)
Move-Item config.py utils/  # CRÍTICO
Move-Item data_loader.py utils/  # CLI apenas
Move-Item benchmark_analyzer.py utils/  # CLI + orchestrator
Move-Item analyzer.py utils/  # CLI apenas

# CLI (Interface de Linha de Comando - OPCIONAL)
Move-Item main.py cli/

# Docs (Documentação)
Move-Item SYSTEM_PROMPT_ORACULO.md docs/
Move-Item ARQUITETURA.md docs/
Move-Item CHANGELOG.md docs/
Move-Item ESTRUTURA_PASTAS.md docs/
Move-Item PLANO_REORGANIZACAO.md docs/
```

### Passo 4: Criar `__init__.py` em Cada Pasta

```python
# core/__init__.py
"""Módulos Core - Lógica de Negócio"""

# integrations/__init__.py
"""Integrações Externas - APIs e Scrapers"""

# api/__init__.py
"""API e Interface - REST e Tools"""

# agents/__init__.py
"""Agentes e Orquestradores - IA e Multi-Agente"""

# utils/__init__.py
"""Utilitários - Config, Loaders, Analyzers"""

# cli/__init__.py
"""Interface de Linha de Comando"""

# docs/__init__.py
"""Documentação"""
```

### Passo 5: Atualizar Imports

Todos os arquivos que importam módulos movidos precisam ser atualizados:

```python
# ANTES
from roteirizador import Roteirizador
from custo_operacional import CustoOperacionalCalculator

# DEPOIS
from core.roteirizador import Roteirizador
from core.custo_operacional import CustoOperacionalCalculator
```

### Passo 4: Criar `__init__.py` em Cada Pasta

```python
# core/__init__.py
"""Módulos Core - Lógica de Negócio"""

# integrations/__init__.py
"""Integrações Externas - APIs e Scrapers"""

# api/__init__.py
"""API e Interface - REST e Tools"""

# agents/__init__.py
"""Agentes e Orquestradores - IA e Multi-Agente"""

# utils/__init__.py
"""Utilitários - Config, Loaders, Analyzers"""
```

---

## ⚠️ Atenção: Imports que Precisam Ser Atualizados

### Arquivos que Importam Módulos Movidos

1. **`api/api_server.py`**:
   - `from roteirizador import` → `from core.roteirizador import`
   - `from custo_operacional import` → `from core.custo_operacional import`
   - `from antt_calculator import` → `from integrations.antt_calculator import`
   - `from geocoding import` → `from integrations.geocoding import`
   - `from orchestrator import` → `from agents.orchestrator import`

2. **`core/roteirizador_completo.py`**:
   - `from roteirizador import` → `from core.roteirizador import`
   - `from custo_operacional import` → `from core.custo_operacional import`
   - `from antt_calculator import` → `from integrations.antt_calculator import`
   - `from geocoding import` → `from integrations.geocoding import`
   - `from google_maps_client import` → `from integrations.google_maps_client import`

3. **`api/openwebui_tools.py`**:
   - Não precisa mudar (só faz HTTP requests)

4. **`agents/orchestrator.py`**:
   - `from google_maps_client import` → `from integrations.google_maps_client import`
   - `from antt_calculator import` → `from integrations.antt_calculator import`
   - `from config import` → `from utils.config import`

---

## 📝 Checklist de Migração

- [ ] Criar estrutura de pastas
- [ ] Mover arquivos para pastas apropriadas
- [ ] Criar `__init__.py` em cada pasta
- [ ] Atualizar imports em todos os arquivos
- [ ] Testar API (`api_server.py`)
- [ ] Testar tools (`openwebui_tools.py`)
- [ ] Atualizar `README.md` com nova estrutura
- [ ] Atualizar `CHANGELOG.md`
- [ ] Commit com mensagem: "refactor: reorganizar estrutura em pastas (core/integrations/api/agents/utils)"

---

## 🎯 Benefícios Esperados

1. ✅ **Clareza de responsabilidades**: Cada pasta tem um propósito claro
2. ✅ **Manutenção facilitada**: Fácil encontrar onde fazer mudanças
3. ✅ **Onboarding rápido**: Nova estrutura é autoexplicativa
4. ✅ **Versionamento claro**: CHANGELOG documenta todas as mudanças
5. ✅ **Redução de regressões**: Dependências explícitas reduzem erros

---

## 🚀 Próximos Passos

1. **Revisar este plano** com o time
2. **Executar migração** em branch separada
3. **Testar tudo** antes de merge
4. **Documentar** qualquer ajuste necessário
5. **Atualizar** documentação de onboarding

---

**Última Atualização**: 2025-01-XX  
**Status**: Proposta - Aguardando Aprovação

