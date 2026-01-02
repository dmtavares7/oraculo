# 📋 Changelog - Oráculo Logístico

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

---

## [Unreleased]

### 📝 System Prompt
- **v12.0.0**: Refatoração completa baseada em princípios de Chain of Thought (CoT) e categorização clara de tools
  - Raciocínio passo a passo antes de chamar tools (5 etapas: Entenda → Categorize → Selecione → Prepare → Execute)
  - Categorização em 7 categorias: Interpretação, Roteirização, Análise Individual, Análise em Lote, Cálculos Isolados, Comparações, Utilitários
  - Árvore de decisão clara para seleção de tools
  - Formatação direta sem filler phrases ("Claro!", "Vou calcular", etc.)
  - Exemplos práticos de raciocínio completo para casos comuns
  - **REGRA CRÍTICA**: Processamento imediato quando usuário envia dados - chama tools na mesma resposta, não espera confirmação
  - Instruções claras sobre Excel: não precisa criar tool, usuário cola como texto e processa diretamente

### 🏗️ Arquitetura
- **Adicionado**: Documento `ARQUITETURA.md` com estrutura clara de responsabilidades
- **Adicionado**: `CHANGELOG.md` para versionamento de mudanças
- **Proposta**: Reorganização em pastas (`core/`, `integrations/`, `api/`, `agents/`)

### 🛠️ Tools
- **Adicionado**: Tool `interpretar_tabela_entregas` para extração automática de pontos
- **Melhorado**: Tool `roteirizar_paradas` agora faz tudo em uma chamada (rota + custos + ANTT + budget)
- **Corrigido**: Removido limite de 20 paradas - suporta BIDs com 80+ pontos

### 🔧 Core
- **Adicionado**: `avaliador_veiculo.py` para avaliação de adequação de veículos
- **Adicionado**: `interpretador_tabela.py` para interpretação automática de tabelas
- **Melhorado**: `roteirizador_completo.py` integra validação com Google Directions API
- **Melhorado**: `custo_operacional.py` agora inclui `capacidade_m3` e `restricoes_acesso`

### 🔌 Integrations
- **Adicionado**: `google_maps_client.py` com método `calculate_route_with_waypoints`
- **Melhorado**: `geocoding.py` com cálculo Haversine + 20% fator terrestre
- **Melhorado**: `antt_calculator.py` com fallback robusto (scraper → tabelas locais → fórmula estática)

### 🌐 API
- **Adicionado**: Endpoint `/api/v1/roteirizar-completo` para roteirização completa
- **Adicionado**: Endpoint `/api/v1/interpretar-tabela` para interpretação de tabelas
- **Corrigido**: Import de `Dict` do `typing` em `api_server.py`

### 📝 Documentação
- **Atualizado**: `SYSTEM_PROMPT_ORACULO.md` v11.0.0 - Foco em uso de tools inteligentes
- **Adicionado**: `ARQUITETURA.md` - Documentação completa da arquitetura

---

## [2.2.0] - 2025-01-XX

### 🛠️ Tools
- **Adicionado**: Tool `interpretar_tabela_entregas` para extração automática de pontos de tabelas
- **Corrigido**: Import de `Any` para `typing.Any` em `openwebui_tools.py`

---

## [2.1.0] - 2025-01-XX

### 🛠️ Tools
- **Removido**: Limite de 20 paradas - suporta BIDs com 80+ pontos
- **Corrigido**: Cálculo de distância acumulada em rotas longas

---

## [2.0.0] - 2025-01-XX

### 🛠️ Tools
- **Refatorado**: Tool `roteirizar_paradas` para usar endpoint `/api/v1/roteirizar-completo`
- **Adicionado**: Parâmetros `budget`, `tipo_carga`, `volume_m3`, `peso_kg`, `restricoes_acesso`
- **Melhorado**: Resposta agora inclui análise completa (rota, custos, ANTT, budget, insights)

### 🔧 Core
- **Adicionado**: `RoteirizadorCompleto` integra roteirização + custos + ANTT + budget
- **Adicionado**: Validação de rotas com Google Directions API
- **Adicionado**: Avaliação de ocupação e tipo de veículo

---

## [1.x.x] - Versões Anteriores

### Notas
- Versões anteriores com chamadas separadas para roteirização e precificação
- Sistema inicial com ferramentas básicas

---

## Tipos de Mudanças

- **Adicionado**: Para novas funcionalidades
- **Modificado**: Para mudanças em funcionalidades existentes
- **Descontinuado**: Para funcionalidades que serão removidas
- **Removido**: Para funcionalidades removidas
- **Corrigido**: Para correção de bugs
- **Segurança**: Para vulnerabilidades

---

**Mantido por**: Time de Desenvolvimento

