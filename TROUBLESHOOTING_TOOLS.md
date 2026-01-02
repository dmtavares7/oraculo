# 🔧 Troubleshooting - Tools Não Sendo Chamadas

**Problema:** LLM não chama as tools, apenas usa base de conhecimento.

---

## ✅ Checklist de Verificação

### 1. Open WebUI está carregando o arquivo de tools?

**Verificar:**
- O arquivo `openwebui_tools.py` está no caminho configurado no Open WebUI?
- A classe se chama exatamente `Tools` (case-sensitive)?
- O Open WebUI foi reiniciado após mudanças no arquivo?

**Solução:**
```bash
# Reiniciar Open WebUI (se Docker)
docker restart open-webui

# Ou reiniciar serviço
# Verificar logs do Open WebUI para erros de importação
```

---

### 2. System Prompt está sendo aplicado?

**Verificar:**
- O `SYSTEM_PROMPT_ORACULO.md` está configurado no Open WebUI?
- O prompt está sendo carregado na conversa atual?
- Há algum erro ao carregar o prompt?

**Solução:**
1. No Open WebUI, vá em **Settings → System Prompt**
2. Cole o conteúdo de `SYSTEM_PROMPT_ORACULO.md`
3. Ou configure para carregar do arquivo
4. **Reinicie a conversa** para aplicar o novo prompt

---

### 3. Tools estão registradas corretamente?

**Verificar estrutura da classe `Tools`:**

```python
class Tools:
    def __init__(self):
        self.api_url = API_BASE_URL
    
    def interpretar_tabela_entregas(self, dados_tabela: str, ...) -> str:
        """Descrição clara da tool"""
        # Implementação
    
    def roteirizar_paradas(self, paradas: List[Dict], ...) -> str:
        """Descrição clara da tool"""
        # Implementação
```

**Requisitos do Open WebUI:**
- ✅ Classe deve se chamar exatamente `Tools`
- ✅ Métodos devem ter docstrings descritivas
- ✅ Tipos de parâmetros devem estar nas anotações
- ✅ Retorno deve ser `str` (Open WebUI espera string)

---

### 4. API está rodando?

**Verificar:**
```bash
# Testar se API está respondendo
curl http://localhost:9999/api/v1/health

# Ou
curl http://host.docker.internal:9999/api/v1/health
```

**Se não estiver rodando:**
```bash
cd Oraculo
python api_server.py
# Ou
.\INICIAR_API.ps1
```

---

### 5. LLM está configurado para usar tools?

**Verificar no Open WebUI:**
- Settings → Model → Tools habilitadas?
- O modelo (Gemini) suporta function calling?
- Há algum erro nos logs do Open WebUI?

---

## 🔍 Diagnóstico Rápido

### Teste 1: Verificar se tools estão disponíveis

No Open WebUI, pergunte:
```
"Quais ferramentas você tem disponível para roteirização?"
```

**Se o LLM listar as tools:** Tools estão carregadas, mas não estão sendo chamadas.

**Se o LLM não mencionar tools:** Tools não estão registradas ou prompt não está sendo aplicado.

---

### Teste 2: Forçar chamada de tool

Pergunte diretamente:
```
"Use a ferramenta interpretar_tabela_entregas com esta tabela: | Cidade | UF |\n|--------|----|\n| São Paulo | SP |"
```

**Se chamar:** Tools funcionam, mas LLM não está detectando quando deve chamar.

**Se não chamar:** Problema na configuração do Open WebUI ou tools não estão registradas.

---

### Teste 3: Verificar logs

**Logs do Open WebUI:**
```bash
# Se Docker
docker logs open-webui

# Procurar por:
# - "Loading tools from..."
# - "Tools class found"
# - Erros de importação
```

**Logs da API:**
```bash
# Verificar se recebe requisições
tail -f logs/api.log
```

---

## 🚨 Problemas Comuns e Soluções

### Problema 1: "No Tools class found"

**Causa:** Classe não se chama `Tools` ou arquivo não está no caminho correto.

**Solução:**
1. Verificar que a classe se chama exatamente `class Tools:`
2. Verificar caminho do arquivo no Open WebUI
3. Reiniciar Open WebUI

---

### Problema 2: LLM não chama tools, só responde teoricamente

**Causa:** System prompt não está sendo aplicado ou LLM não está detectando necessidade de tools.

**Solução:**
1. **Recarregar system prompt:**
   - Copiar conteúdo de `SYSTEM_PROMPT_ORACULO.md`
   - Colar em Settings → System Prompt no Open WebUI
   - **Reiniciar conversa** (não apenas recarregar página)

2. **Verificar se prompt está ativo:**
   - No Open WebUI, verificar se o prompt aparece na configuração da conversa
   - Se usar "Custom Instructions", verificar se está configurado

3. **Forçar uso de tools no prompt:**
   - Adicionar no início do prompt: "SEMPRE use ferramentas quando disponíveis. NUNCA dê respostas teóricas sem executar."

---

### Problema 3: Tools chamam mas retornam erro

**Causa:** API não está rodando ou URL incorreta.

**Solução:**
1. Verificar se API está rodando: `curl http://localhost:9999/api/v1/health`
2. Verificar variável `ORACULO_API_URL` no Open WebUI
3. Se Docker, usar `http://host.docker.internal:9999`
4. Se local, usar `http://localhost:9999`

---

### Problema 4: LLM chama tool errada

**Causa:** Prompt não está claro sobre qual tool usar.

**Solução:**
1. Revisar árvore de decisão no `SYSTEM_PROMPT_ORACULO.md`
2. Adicionar exemplos mais explícitos
3. Melhorar categorização de tools

---

## 🔄 Passos para Reiniciar Tudo

### 1. Reiniciar API
```bash
cd Oraculo
# Parar API (Ctrl+C se rodando)
python api_server.py
# Ou
.\INICIAR_API.ps1
```

### 2. Reiniciar Open WebUI
```bash
# Se Docker
docker restart open-webui

# Se serviço local
# Reiniciar serviço do Open WebUI
```

### 3. Recarregar System Prompt
1. Abrir Open WebUI
2. Settings → System Prompt
3. Copiar conteúdo de `SYSTEM_PROMPT_ORACULO.md`
4. Colar e salvar
5. **Criar nova conversa** (não usar conversa antiga)

### 4. Testar
```
"Roteirize estes pontos: São Paulo SP, Campinas SP, Jundiaí SP. Base: Barueri SP"
```

**Resultado esperado:**
- LLM chama `roteirizar_paradas()` imediatamente
- Não pede confirmação
- Apresenta resultados calculados

---

## 📋 Checklist Final

- [ ] API está rodando e respondendo em `http://localhost:9999`
- [ ] `openwebui_tools.py` está no caminho configurado no Open WebUI
- [ ] Classe se chama exatamente `Tools`
- [ ] System prompt está configurado no Open WebUI
- [ ] **Nova conversa criada** após configurar prompt
- [ ] Open WebUI foi reiniciado após mudanças
- [ ] Tools aparecem quando perguntar "quais ferramentas você tem?"

---

## 🆘 Se Nada Funcionar

1. **Verificar versão do Open WebUI:**
   - Versões antigas podem ter problemas com tools
   - Atualizar para versão mais recente

2. **Testar com prompt mínimo:**
   ```
   Você tem acesso a ferramentas. SEMPRE use ferramentas quando disponíveis.
   Para roteirização, use roteirizar_paradas().
   Para interpretar tabelas, use interpretar_tabela_entregas().
   ```

3. **Verificar modelo LLM:**
   - Gemini deve suportar function calling
   - Verificar se está usando modelo compatível

4. **Logs completos:**
   - Habilitar logs detalhados no Open WebUI
   - Verificar erros de importação ou execução

---

**Última Atualização:** 2025-01-XX

