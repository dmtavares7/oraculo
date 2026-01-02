#!/usr/bin/env python3
"""
Script de Verificação de Tools
Verifica se as tools estão configuradas corretamente para Open WebUI
"""

import sys
import inspect
from pathlib import Path

# Adiciona diretório ao path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from openwebui_tools import Tools
    print("[OK] Classe Tools importada com sucesso")
except ImportError as e:
    print(f"❌ ERRO ao importar Tools: {e}")
    sys.exit(1)

# Verifica estrutura da classe
print("\n📋 Verificando estrutura da classe Tools...")

# Verifica se classe existe
if not hasattr(Tools, '__name__'):
    print("[ERRO] Classe Tools nao encontrada")
    sys.exit(1)

print(f"[OK] Classe encontrada: {Tools.__name__}")

# Lista métodos públicos (tools)
methods = [m for m in dir(Tools) if not m.startswith('_') and callable(getattr(Tools, m))]
tools = [m for m in methods if m != '__init__']

print(f"\n🔧 Tools encontradas ({len(tools)}):")
for i, tool in enumerate(tools, 1):
    method = getattr(Tools, tool)
    sig = inspect.signature(method)
    doc = method.__doc__ or "Sem descrição"
    doc_short = doc.split('\n')[0][:60] + "..." if len(doc) > 60 else doc.split('\n')[0]
    print(f"  {i}. {tool}{sig}")
    print(f"     {doc_short}")

# Verifica métodos críticos
critical_tools = ['interpretar_tabela_entregas', 'roteirizar_paradas', 'analisar_frete']
missing = [t for t in critical_tools if t not in tools]

if missing:
    print(f"\n[AVISO] Tools criticas faltando: {missing}")
    sys.exit(1)

print(f"\n[OK] Todas as tools criticas estao presentes")

# Verifica se métodos retornam str (requisito Open WebUI)
print("\n📝 Verificando tipos de retorno...")
for tool in critical_tools:
    method = getattr(Tools, tool)
    sig = inspect.signature(method)
    return_annotation = sig.return_annotation
    
    if return_annotation == str or return_annotation == 'str':
        print(f"  [OK] {tool}: retorna str")
    else:
        print(f"  [AVISO] {tool}: retorna {return_annotation} (Open WebUI espera str)")

print("\n[OK] Verificacao concluida!")
print("\n[INFO] Proximos passos:")
print("  1. Verificar se Open WebUI está configurado para carregar este arquivo")
print("  2. Recarregar system prompt no Open WebUI")
print("  3. Criar nova conversa após recarregar prompt")
print("  4. Testar: 'Roteirize: São Paulo SP, Campinas SP. Base: Barueri SP'")

