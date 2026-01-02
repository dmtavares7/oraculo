# 🔧 Resumo: LLM Não Chama Tools

## Problema
LLM não chama as tools, apenas usa base de conhecimento.

---

## ✅ Solução Rápida (3 Passos)

### 1. Verificar API
```bash
curl http://localhost:9999/api/v1/health
```
Se não responder, iniciar:
```bash
cd Oraculo
python api_server.py
```

### 2. Recarregar System Prompt no Open WebUI

**CRÍTICO:** Fazer na ordem correta:

1. Abrir Open WebUI
2. Ir em **Settings** → **System Prompt** (ou "Custom Instructions")
3. **Copiar TODO o conteúdo** de `SYSTEM_PROMPT_ORACULO.md`
4. **Colar** no campo System Prompt
5. **SALVAR**
6. **CRIAR NOVA CONVERSA** (não usar conversa antiga!)

### 3. Reiniciar Open WebUI (se necessário)
```bash
# Se Docker
docker restart open-webui
```

---

## 🔍 Verificar se Funcionou

### Teste 1: Perguntar sobre tools
```
"Quais ferramentas você tem disponíveis?"
```
**Esperado:** LLM lista as tools.

### Teste 2: Forçar uso
```
"Use roteirizar_paradas com estas paradas: [{'local': 'São Paulo SP', 'tipo': 'entrega'}]. Base: Barueri SP"
```
**Esperado:** LLM chama a tool e retorna resultados.

---

## 🚨 Se Ainda Não Funcionar

1. **Verificar logs do Open WebUI:**
   - Procurar por "Loading tools from..."
   - Procurar por erros de importação

2. **Verificar estrutura:**
   - Classe se chama exatamente `Tools`?
   - Arquivo `openwebui_tools.py` está no caminho correto?

3. **Verificar modelo LLM:**
   - Gemini suporta function calling?
   - Versão do Open WebUI atualizada?

---

## 📋 Checklist

- [ ] API rodando (`curl http://localhost:9999/api/v1/health`)
- [ ] System prompt copiado de `SYSTEM_PROMPT_ORACULO.md`
- [ ] System prompt colado em Settings → System Prompt
- [ ] System prompt **SALVO**
- [ ] **NOVA CONVERSA criada** (não usar conversa antiga)
- [ ] Open WebUI reiniciado (se necessário)

---

**Última Atualização:** 2025-01-XX

