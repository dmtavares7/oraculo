# 🔄 Como Recarregar Tools no Open WebUI

**Problema:** LLM não chama tools, apenas usa base de conhecimento.

---

## ✅ Solução Rápida (3 Passos)

### 1. Verificar se API está rodando

```bash
# Testar
curl http://localhost:9999/api/v1/health

# Se não responder, iniciar:
cd Oraculo
python api_server.py
```

### 2. Recarregar System Prompt no Open WebUI

1. Abrir Open WebUI
2. Ir em **Settings** (ou configurações da conversa)
3. Procurar **"System Prompt"** ou **"Custom Instructions"**
4. Copiar TODO o conteúdo de `SYSTEM_PROMPT_ORACULO.md`
5. Colar e **SALVAR**
6. **CRIAR NOVA CONVERSA** (não usar conversa antiga!)

### 3. Reiniciar Open WebUI (se necessário)

```bash
# Se Docker
docker restart open-webui

# Se serviço local
# Reiniciar serviço do Open WebUI
```

---

## 🔍 Verificar se Tools Estão Carregadas

### Teste 1: Perguntar sobre tools

No Open WebUI, pergunte:
```
"Quais ferramentas você tem disponíveis para roteirização e análise de frete?"
```

**Resultado esperado:**
- LLM lista as tools: `interpretar_tabela_entregas`, `roteirizar_paradas`, `analisar_frete`, etc.

**Se não listar:** Tools não estão carregadas ou prompt não está sendo aplicado.

---

### Teste 2: Forçar uso de tool

Pergunte diretamente:
```
"Use a ferramenta roteirizar_paradas com estas paradas: [{'local': 'São Paulo SP', 'tipo': 'entrega'}, {'local': 'Campinas SP', 'tipo': 'entrega'}]. Base: Barueri SP"
```

**Resultado esperado:**
- LLM chama a tool e retorna resultados calculados.

**Se não chamar:** Problema na configuração do Open WebUI.

---

## 🚨 Problemas Comuns

### Problema 1: "No Tools class found"

**Causa:** Classe não se chama `Tools` ou arquivo não está no caminho.

**Solução:**
1. Verificar que `openwebui_tools.py` tem `class Tools:`
2. Verificar caminho do arquivo no Open WebUI
3. Reiniciar Open WebUI

---

### Problema 2: LLM não chama tools

**Causa:** System prompt não está sendo aplicado.

**Solução:**
1. **Copiar prompt completo** de `SYSTEM_PROMPT_ORACULO.md`
2. **Colar em Settings → System Prompt**
3. **SALVAR**
4. **CRIAR NOVA CONVERSA** (importante!)
5. Testar novamente

---

### Problema 3: Tools chamam mas retornam erro

**Causa:** API não está rodando.

**Solução:**
```bash
# Verificar se API está rodando
curl http://localhost:9999/api/v1/health

# Se não responder, iniciar:
cd Oraculo
python api_server.py
```

---

## 📋 Checklist Completo

- [ ] API está rodando (`curl http://localhost:9999/api/v1/health`)
- [ ] `openwebui_tools.py` está no caminho configurado
- [ ] Classe se chama exatamente `Tools` (case-sensitive)
- [ ] System prompt foi copiado de `SYSTEM_PROMPT_ORACULO.md`
- [ ] System prompt foi colado em Settings → System Prompt
- [ ] System prompt foi **SALVO**
- [ ] **NOVA CONVERSA foi criada** (não usar conversa antiga)
- [ ] Open WebUI foi reiniciado (se necessário)

---

## 🎯 Teste Final

Após seguir todos os passos, teste:

```
"Roteirize estes pontos: São Paulo SP, Campinas SP, Jundiaí SP. Base: Barueri SP. Veículo: truck."
```

**Resultado esperado:**
- LLM chama `roteirizar_paradas()` imediatamente
- Não pede confirmação
- Apresenta rota otimizada, custos, ANTT, insights

**Se não funcionar:**
- Verificar logs do Open WebUI
- Verificar se modelo LLM suporta function calling
- Verificar versão do Open WebUI (atualizar se necessário)

---

**Última Atualização:** 2025-01-XX

