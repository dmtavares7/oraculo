"""
Oráculo Logístico - Tools para Open WebUI v5.0
==============================================
Otimizado para LLMs + OR-Tools backend

PADRÃO SEGUIDO: Tools internas do Claude
- Parâmetros SIMPLES (str, int, float, bool)
- Docstrings curtas com exemplos
- Tool faz o parsing interno
- Zero List[Dict] nos parâmetros

BACKEND: OR-Tools VRP
- Clustering automático
- Múltiplos veículos nativo
- Cada rota ≤20 paradas (Google Maps OK)
"""

import os
import requests
from typing import Optional, Dict, Any
from loguru import logger

API_BASE_URL = os.getenv("ORACULO_API_URL", "http://host.docker.internal:9999")


class Tools:
    """Oráculo Logístico v5.0 - Tools otimizadas + OR-Tools"""
    
    def __init__(self):
        self.api_url = API_BASE_URL

    def _request(self, endpoint: str, data: Dict = None, timeout: int = 300) -> Dict:
        """Faz requisição HTTP para a API."""
        try:
            resp = requests.post(f"{self.api_url}{endpoint}", json=data or {}, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            return {"success": False, "error": str(e)}

    # =========================================================================
    # TOOL 1: ANALISAR FRETE (ponto a ponto)
    # =========================================================================
    def analisar_frete(
        self,
        origem: str,
        destino: str,
        veiculo: str = "carreta",
        preco_oferecido: float = 0,
    ) -> str:
        """
        Analisa viabilidade de frete ponto-a-ponto.
        
        Retorna: distância, custo operacional, piso ANTT, preços sugeridos, decisão.
        
        Exemplos:
            analisar_frete("Limeira SP", "Goiania GO")
            analisar_frete("Sao Paulo SP", "Curitiba PR", "truck", 5000)
        """
        data = {"origem": origem, "destino": destino, "tipo_veiculo": veiculo}
        if preco_oferecido > 0:
            data["preco_oferecido"] = preco_oferecido
        
        r = self._request("/api/v1/analyze-frete", data)
        
        if not r.get("success"):
            return f"❌ ERRO: {r.get('error', 'Erro desconhecido')}"
        
        dist = r.get("distancia_km", 0)
        custo = r.get("custo_operacional", 0)
        piso = r.get("piso_antt", 0)
        precos = r.get("precos_sugeridos", {})
        decisao = r.get("decisao", {})
        
        if isinstance(decisao, dict):
            dec_txt = f"{decisao.get('emoji', '')} {decisao.get('texto', 'N/A')}"
        else:
            dec_txt = str(decisao)
        
        resp = f"""
✅ ANÁLISE DE FRETE
===================
📍 {origem} → {destino}
🚛 Veículo: {veiculo}
🛣️ Distância: {dist:,.0f} km

💰 Custo Operacional: R$ {custo:,.2f}
📋 Piso ANTT: R$ {piso:,.2f}

💲 PREÇOS SUGERIDOS
   Mínimo (+15%): R$ {precos.get('preco_minimo', 0):,.2f}
   Ideal (+25%): R$ {precos.get('preco_ideal', 0):,.2f}
   Premium (+35%): R$ {precos.get('preco_premium', 0):,.2f}

🎯 DECISÃO: {dec_txt}
"""
        if preco_oferecido > 0:
            margem = ((preco_oferecido - custo) / custo * 100) if custo > 0 else 0
            resp += f"\n💵 Preço oferecido: R$ {preco_oferecido:,.2f} (margem: {margem:.1f}%)"
        
        return resp

    # =========================================================================
    # TOOL 2: ROTEIRIZAR TABELA (PRINCIPAL - usa OR-Tools)
    # =========================================================================
    def roteirizar_tabela(
        self,
        tabela: str,
        base: str,
        veiculo: str = "truck",
        entregas_por_rota: int = 9,
    ) -> str:
        """
        🎯 TOOL PRINCIPAL: Roteiriza entregas de uma tabela com OR-Tools.
        
        ⚠️ USE ESTA TOOL quando o usuário enviar uma tabela/planilha com endereços.
        Esta tool faz TUDO automaticamente:
        1. Extrai TODOS os endereços da tabela
        2. Geocodifica todos os pontos
        3. Otimiza rotas com OR-Tools
        4. Calcula custos, ANTT e preços
        
        Args:
            tabela: Tabela colada (markdown table, CSV, texto). 
                    COLE EXATAMENTE como recebeu do usuário.
            base: Cidade base de saída/retorno (ex: "Barueri SP")
            veiculo: vuc, toco, truck, carreta, bitrem, rodotrem
            entregas_por_rota: Máximo de entregas por rota (default: 9, max: 20)
        
        Retorna:
            Roteirização completa com todas as rotas, custos e preços.
        
        Exemplos:
            roteirizar_tabela("| Rua | Nº | Cidade | UF |...", "Barueri SP")
            roteirizar_tabela("| Cidade | UF |...", "Barueri SP", "truck", 7)
        """
        # 1. Interpreta tabela (extrai TODOS os endereços)
        r1 = self._request("/api/v1/interpretar-tabela", {
            "dados_tabela": tabela,
            "remover_duplicatas": True
        }, timeout=60)
        
        if not r1.get("success"):
            return f"❌ ERRO ao interpretar tabela: {r1.get('error')}"
        
        paradas = r1.get("paradas", [])
        total_extraido = r1.get("total_extraido", 0)
        
        if not paradas:
            return f"❌ Nenhuma parada extraída da tabela. Verifique se a tabela tem colunas de endereço (Cidade, UF, Rua, etc)."
        
        total = len(paradas)
        
        # Log de estatísticas
        if total < total_extraido:
            logger.warning(f"Paradas extraídas: {total} de {total_extraido} (duplicatas removidas)")
        
        # 2. Roteiriza com OR-Tools (múltiplas rotas) - endpoint completo faz tudo
        # Converte paradas para formato esperado
        paradas_formatadas = []
        for p in paradas:
            parada = {"local": p.get("local", "")}
            if p.get("tipo"):
                parada["tipo"] = p["tipo"]
            if p.get("peso_kg"):
                parada["peso_kg"] = p["peso_kg"]
            if p.get("volume_m3"):
                parada["volume_m3"] = p["volume_m3"]
            paradas_formatadas.append(parada)
        
        r2 = self._request("/api/v1/roteirizar-completo", {
            "paradas": paradas_formatadas,
            "base": base,
            "veiculo": veiculo,
            "retornar_base": True
        }, timeout=600)
        
        if not r2.get("success"):
            return f"❌ ERRO ao roteirizar: {r2.get('error')}"
        
        # 3. Formata resultado
        if r2.get("texto_formatado"):
            return f"""
✅ ROTEIRIZAÇÃO COMPLETA (OR-Tools)
====================================
📊 Entregas extraídas: {total}
📍 Base: {base}
🚛 Veículo: {veiculo}
📦 Max entregas/rota: {entregas_por_rota}

{r2['texto_formatado']}
"""
        
        # Fallback: monta texto
        rotas = r2.get("rotas", [])
        resumo = r2.get("resumo", {})
        
        resp = f"""
✅ ROTEIRIZAÇÃO COMPLETA (OR-Tools)
====================================
📊 Entregas: {total}
📊 Rotas criadas: {len(rotas)}
📍 Base: {base}
🚛 Veículo: {veiculo}

"""
        for rota in rotas:
            resp += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📦 {rota.get('nome', 'Rota')}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛣️ Distância: {rota.get('distancia_total_km', 0):,.2f} km
⏱️ Tempo: {rota.get('tempo_formatado', 'N/A')}
💰 Custo: R$ {rota.get('custos', {}).get('custo_operacional', 0):,.2f}
📋 Piso ANTT: R$ {rota.get('custos', {}).get('piso_antt', 0):,.2f}
🗺️ Maps: {rota.get('link_google_maps', 'N/A')}

"""
            for p in rota.get('sequencia_otimizada', [])[:15]:
                ordem = p.get('ordem', 0)
                local = p.get('local', '')
                tipo = p.get('tipo', '').upper()
                if ordem == 0:
                    resp += f"   {ordem}. 🏠 {local} (SAÍDA)\n"
                elif tipo == 'BASE':
                    resp += f"   {ordem}. 🏠 {local} (RETORNO)\n"
                else:
                    resp += f"   {ordem}. 📦 {local}\n"
            
            if len(rota.get('sequencia_otimizada', [])) > 15:
                resp += f"   ... (+{len(rota['sequencia_otimizada']) - 15} paradas)\n"
        
        resp += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 RESUMO TOTAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛣️ Distância Total: {resumo.get('distancia_total_km', 0):,.2f} km
💰 Custo Total: R$ {resumo.get('custo_operacional_total', 0):,.2f}
📋 Piso ANTT Total: R$ {resumo.get('piso_antt_total', 0):,.2f}

💲 PREÇOS SUGERIDOS
   Mínimo: R$ {resumo.get('precos_sugeridos', {}).get('preco_minimo', 0):,.2f}
   Ideal: R$ {resumo.get('precos_sugeridos', {}).get('preco_ideal', 0):,.2f}
   Premium: R$ {resumo.get('precos_sugeridos', {}).get('preco_premium', 0):,.2f}
"""
        return resp
    
    def _dividir_em_rotas(self, paradas, base, veiculo, max_por_rota):
        """Divide paradas em rotas (fallback se OR-Tools não disponível)."""
        rotas = []
        for i in range(0, len(paradas), max_por_rota):
            chunk = paradas[i:i + max_por_rota]
            rotas.append({
                "nome": f"Rota {len(rotas) + 1}",
                "paradas": chunk,
                "base": base,
                "veiculo": veiculo,
                "retornar_base": True
            })
        return rotas

    # =========================================================================
    # TOOL 3: ROTEIRIZAR CIDADES (lista simples)
    # =========================================================================
    def roteirizar_cidades(
        self,
        cidades: str,
        base: str,
        veiculo: str = "truck",
    ) -> str:
        """
        Roteiriza lista de cidades separadas por vírgula.
        
        Args:
            cidades: Lista separada por vírgula (ex: "Campinas SP, Santos SP, Jundiai SP")
            base: Cidade base (ex: "Barueri SP")
            veiculo: vuc, toco, truck, carreta, bitrem, rodotrem
        
        Exemplo:
            roteirizar_cidades("Campinas SP, Santos SP, Sorocaba SP", "Barueri SP")
        """
        lista = [c.strip() for c in cidades.split(",") if c.strip()]
        
        if not lista:
            return "❌ Nenhuma cidade informada. Use: 'Cidade1 UF, Cidade2 UF, ...'"
        
        paradas = [{"local": c, "tipo": "entrega"} for c in lista]
        
        r = self._request("/api/v1/roteirizar-completo", {
            "paradas": paradas,
            "base": base,
            "veiculo": veiculo,
            "retornar_base": True
        }, timeout=300)
        
        if not r.get("success"):
            return f"❌ ERRO: {r.get('error')}"
        
        if r.get("texto_formatado"):
            return r["texto_formatado"]
        
        dist = r.get("distancia_total_km", 0)
        custos = r.get("custos", {})
        
        return f"""
✅ ROTA OTIMIZADA
=================
📍 Base: {base}
🚛 Veículo: {veiculo}
📦 Paradas: {len(lista)}
🛣️ Distância: {dist:,.2f} km
💰 Custo: R$ {custos.get('custo_operacional', 0):,.2f}
📋 Piso ANTT: R$ {custos.get('piso_antt', 0):,.2f}
🗺️ Maps: {r.get('link_google_maps', 'N/A')}
"""

    # =========================================================================
    # TOOL 4: CALCULAR CUSTO
    # =========================================================================
    def calcular_custo(
        self,
        distancia_km: float,
        veiculo: str = "carreta",
        com_retorno: bool = False,
    ) -> str:
        """
        Calcula custo operacional para uma distância.
        
        Exemplos:
            calcular_custo(500, "truck")
            calcular_custo(1000, "carreta", True)
        """
        r = self._request("/api/v1/calculate-custo", {
            "distancia_km": distancia_km,
            "tipo_veiculo": veiculo,
            "tem_retorno_garantido": com_retorno
        })
        
        if not r.get("success"):
            return f"❌ ERRO: {r.get('error')}"
        
        custo = r.get("custo_total", 0)
        breakdown = r.get("breakdown", {})
        
        return f"""
✅ CUSTO OPERACIONAL
====================
🛣️ Distância: {distancia_km:,.0f} km
🚛 Veículo: {veiculo}
🔄 Retorno garantido: {'Sim' if com_retorno else 'Não'}

💰 CUSTO TOTAL: R$ {custo:,.2f}
💰 Custo/km: R$ {custo/distancia_km:.2f}

📊 BREAKDOWN
   Combustível: R$ {breakdown.get('combustivel', {}).get('custo_total', 0):,.2f}
   Manutenção: R$ {breakdown.get('manutencao', {}).get('custo_total', 0):,.2f}
   Pneus: R$ {breakdown.get('pneus', {}).get('custo_total', 0):,.2f}
   Motorista: R$ {breakdown.get('motorista', {}).get('custo_total', 0):,.2f}
"""

    # =========================================================================
    # TOOL 5: CALCULAR PISO ANTT
    # =========================================================================
    def calcular_antt(
        self,
        distancia_km: float,
        eixos: int = 6,
        retorno_vazio: bool = True,
    ) -> str:
        """
        Calcula piso mínimo ANTT.
        
        Eixos: 2=VUC, 3=Toco, 4=Truck, 6=Carreta, 7=Bitrem, 9=Rodotrem
        
        Exemplos:
            calcular_antt(500, 6)
            calcular_antt(1000, 4, False)
        """
        r = self._request("/api/v1/piso-antt", {
            "distancia_km": distancia_km,
            "numero_eixos": eixos,
            "tem_retorno_vazio": retorno_vazio
        })
        
        if not r.get("success"):
            return f"❌ ERRO: {r.get('error')}"
        
        piso = r.get("piso_minimo", 0)
        
        return f"""
✅ PISO MÍNIMO ANTT
===================
🛣️ Distância: {distancia_km:,.0f} km
🔢 Eixos: {eixos}
🔄 Retorno vazio: {'Sim' if retorno_vazio else 'Não'}

📊 PISO MÍNIMO: R$ {piso:,.2f}

💲 PREÇOS SUGERIDOS
   Mínimo (+15%): R$ {piso * 1.15:,.2f}
   Ideal (+25%): R$ {piso * 1.25:,.2f}
   Premium (+35%): R$ {piso * 1.35:,.2f}
"""

    # =========================================================================
    # TOOL 6: COMPARAR FRETES (batch)
    # =========================================================================
    def comparar_fretes(
        self,
        rotas: str,
        veiculo: str = "carreta",
    ) -> str:
        """
        Compara múltiplos fretes de uma vez.
        
        Args:
            rotas: Formato "Origem>Destino, Origem>Destino, ..."
            veiculo: vuc, toco, truck, carreta, bitrem, rodotrem
        
        Exemplo:
            comparar_fretes("Sao Paulo SP>Goiania GO, Sao Paulo SP>Curitiba PR")
        """
        lista = []
        for rota in rotas.split(","):
            rota = rota.strip()
            if ">" in rota:
                partes = rota.split(">")
                if len(partes) == 2:
                    lista.append({
                        "origem": partes[0].strip(),
                        "destino": partes[1].strip(),
                        "tipo_veiculo": veiculo
                    })
        
        if not lista:
            return "❌ Formato inválido. Use: 'Origem>Destino, Origem>Destino, ...'"
        
        r = self._request("/api/v1/analyze-batch", {"rotas": lista}, timeout=180)
        
        if not r.get("success"):
            return f"❌ ERRO: {r.get('error')}"
        
        resultados = r.get("resultados", [])
        
        resp = f"""
✅ COMPARATIVO DE FRETES
========================
📊 Rotas analisadas: {len(resultados)}
🚛 Veículo: {veiculo}

"""
        for i, res in enumerate(resultados, 1):
            resp += f"""
📍 ROTA {i}: {res.get('origem', 'N/A')} → {res.get('destino', 'N/A')}
   🛣️ Distância: {res.get('distancia_km', 0):,.0f} km
   💰 Custo: R$ {res.get('custo_operacional', 0):,.2f}
   📋 Piso ANTT: R$ {res.get('piso_antt', 0):,.2f}
   💲 Preço ideal: R$ {res.get('preco_ideal', 0):,.2f}
"""
        
        return resp

    # =========================================================================
    # TOOL 7: CONSULTAR ICMS
    # =========================================================================
    def consultar_icms(
        self,
        origem_uf: str,
        destino_uf: str,
    ) -> str:
        """
        Consulta alíquota ICMS interestadual.
        
        Exemplo:
            consultar_icms("SP", "GO")
        """
        r = self._request("/api/v1/icms", {
            "origem_uf": origem_uf.upper(),
            "destino_uf": destino_uf.upper()
        })
        
        if "error" in r:
            return f"❌ ERRO: {r['error']}"
        
        return f"""
✅ ICMS INTERESTADUAL
=====================
📍 {origem_uf.upper()} → {destino_uf.upper()}
📊 Alíquota: {r.get('aliquota', 0)}%
"""