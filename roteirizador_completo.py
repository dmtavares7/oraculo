#!/usr/bin/env python3
"""
Módulo de Roteirização Completa v2.0 (com OR-Tools)
====================================================
Integra: OR-Tools VRP + Custo Operacional + Piso ANTT + Budget

MUDANÇAS v2.0:
- Usa OR-Tools em vez de Nearest Neighbor + 2-opt
- Suporta múltiplos veículos nativamente
- Clustering automático por proximidade
- Cada rota ≤20 paradas (cabe no Google Maps)
- Validação Directions por rota (não estoura limite)
"""

from typing import Dict, List, Optional
from loguru import logger

from roteirizador import RoteirizadorORTools
from custo_operacional import CustoOperacionalCalculator
from antt_calculator import ANTTCalculator
from geocoding import GeocodingService
from google_maps_client import GoogleMapsClient


class RoteirizadorCompletoV2:
    """
    Roteirizador Completo usando OR-Tools.
    
    Fluxo:
    1. OR-Tools divide em rotas otimizadas (≤20 paradas cada)
    2. Para cada rota: valida com Google Directions (≤25 waypoints OK)
    3. Calcula custo operacional de cada rota
    4. Calcula piso ANTT de cada rota
    5. Agrega resultados
    """
    
    def __init__(self, google_maps_api_key: Optional[str] = None):
        """
        Inicializa o roteirizador completo v2.
        
        Args:
            google_maps_api_key: Chave da API do Google Maps
        """
        self.api_key = google_maps_api_key
        self.roteirizador = None
        self.google_maps = None
        self.geocoding = None
        
        if google_maps_api_key:
            self.geocoding = GeocodingService(api_key=google_maps_api_key)
            self.roteirizador = RoteirizadorORTools(geocoding_service=self.geocoding)
            self.google_maps = GoogleMapsClient(api_key=google_maps_api_key)
        
        self.custo_calc = CustoOperacionalCalculator()
        self.antt_calc = ANTTCalculator()
        
        logger.info("RoteirizadorCompletoV2 inicializado")
    
    def roteirizar_com_custos(
        self,
        paradas: List[Dict],
        base: str,
        veiculo: str = "carreta",
        retornar_base: bool = True,
        budget: Optional[float] = None,
        tem_retorno_garantido: bool = False,
        hora_saida: str = "08:00",
        tipo_carga: str = "geral",
        max_paradas_por_rota: int = 20,
        num_veiculos: Optional[int] = None
    ) -> Dict:
        """
        Roteiriza E calcula custos usando OR-Tools.
        
        Args:
            paradas: Lista de paradas [{"local": "Cidade UF", "tipo": "entrega"}, ...]
            base: Base de saída/retorno
            veiculo: Tipo de veículo (vuc, toco, truck, carreta, bitrem, rodotrem)
            retornar_base: Se deve retornar à base ao final
            budget: Orçamento máximo disponível (opcional)
            tem_retorno_garantido: Se tem carga de retorno garantida
            hora_saida: Hora de saída (HH:MM)
            tipo_carga: Tipo de carga para cálculo ANTT
            max_paradas_por_rota: Máximo de paradas por rota (default: 20)
            num_veiculos: Número de veículos (None = calcula automaticamente)
        
        Returns:
            Dict completo com rotas, custos, ANTT, etc.
        """
        try:
            # 1. ROTEIRIZAÇÃO COM OR-TOOLS
            logger.info(f"Fase 1: Roteirizando {len(paradas)} paradas com OR-Tools...")
            
            if not self.roteirizador:
                return {
                    'success': False,
                    'error': 'Roteirizador não disponível. Configure GOOGLE_MAPS_API_KEY.'
                }
            
            resultado_ortools = self.roteirizador.roteirizar_multiplos_veiculos(
                paradas=paradas,
                base=base,
                num_veiculos=num_veiculos,
                max_paradas_por_veiculo=max_paradas_por_rota,
                retornar_base=retornar_base,
                hora_saida=hora_saida
            )
            
            if not resultado_ortools.get('success'):
                return resultado_ortools
            
            rotas = resultado_ortools['rotas']
            logger.info(f"OR-Tools criou {len(rotas)} rotas")
            
            # 2. PARA CADA ROTA: VALIDA + CALCULA CUSTOS
            rotas_completas = []
            custo_total_global = 0
            piso_antt_total_global = 0
            distancia_total_global = 0
            
            for rota in rotas:
                logger.info(f"Processando {rota['nome']}: {rota['paradas_count']} paradas...")
                
                # 2.1 Validação com Google Directions (≤25 waypoints)
                distancia_rota = rota['distancia_total_km']
                tempo_rota = rota['tempo_total_min']
                validacao_directions = None
                
                if self.google_maps and rota['paradas_count'] > 0:
                    waypoints = []
                    for p in rota['sequencia_otimizada'][1:-1]:
                        if p['tipo'] != 'base':
                            waypoints.append(p['local'])
                    
                    if waypoints and len(waypoints) <= 23:  # Margem de segurança
                        resultado_directions = self.google_maps.calculate_route_with_waypoints(
                            origin=base,
                            destination=base if retornar_base else waypoints[-1],
                            waypoints=waypoints if retornar_base else waypoints[:-1],
                            optimize_waypoints=False
                        )
                        
                        if resultado_directions.get('success'):
                            distancia_directions = resultado_directions['distancia_total_km']
                            tempo_directions = int(resultado_directions['tempo_total_min'])
                            
                            validacao_directions = {
                                'distancia_km': distancia_directions,
                                'tempo_min': tempo_directions,
                                'diferenca_km': round(distancia_directions - distancia_rota, 2),
                                'fonte': 'Google Directions API'
                            }
                            
                            # Usa distância real do Google
                            distancia_rota = distancia_directions
                            tempo_rota = tempo_directions
                            
                            logger.info(f"  Validado: {distancia_rota:.0f} km (Directions)")
                        else:
                            logger.warning(f"  Falha Directions: {resultado_directions.get('error')}")
                    else:
                        logger.info(f"  Pulando Directions ({len(waypoints)} waypoints)")
                
                # 2.2 Cálculo de Custo Operacional
                custo_result = self.custo_calc.calcular_custo_operacional(
                    distancia_km=distancia_rota,
                    tipo_veiculo=veiculo,
                    tem_retorno_garantido=tem_retorno_garantido
                )
                custo_operacional = custo_result.get('custo_total', 0)
                
                # 2.3 Cálculo de Piso ANTT
                eixos = self._get_eixos_veiculo(veiculo)
                piso_result = self.antt_calc.calculate_piso_antt(
                    distancia_km=distancia_rota,
                    numero_eixos=eixos,
                    tipo_carga=tipo_carga,
                    tem_retorno_vazio=not tem_retorno_garantido
                )
                piso_antt = piso_result.get('piso_minimo', 0)
                
                # 2.4 Preços sugeridos
                preco_minimo = max(custo_operacional, piso_antt) * 1.15
                preco_ideal = max(custo_operacional, piso_antt) * 1.25
                preco_premium = max(custo_operacional, piso_antt) * 1.35
                
                # 2.5 Monta resultado da rota
                rota_completa = {
                    'nome': rota['nome'],
                    'sequencia_otimizada': rota['sequencia_otimizada'],
                    'paradas_count': rota['paradas_count'],
                    'distancia_total_km': round(distancia_rota, 2),
                    'tempo_total_min': tempo_rota,
                    'tempo_formatado': f"{tempo_rota // 60}h{tempo_rota % 60}min",
                    'link_google_maps': rota['link_google_maps'],
                    'custos': {
                        'custo_operacional': round(custo_operacional, 2),
                        'piso_antt': round(piso_antt, 2),
                        'custo_por_km': round(custo_operacional / distancia_rota, 2) if distancia_rota > 0 else 0,
                        'preco_minimo_sugerido': round(preco_minimo, 2),
                        'preco_ideal_sugerido': round(preco_ideal, 2),
                        'preco_premium_sugerido': round(preco_premium, 2)
                    },
                    'validacao_directions': validacao_directions
                }
                
                rotas_completas.append(rota_completa)
                custo_total_global += custo_operacional
                piso_antt_total_global += piso_antt
                distancia_total_global += distancia_rota
            
            # 3. AGREGAÇÃO
            logger.info("Fase 3: Agregando resultados...")
            
            # Análise de budget
            analise_budget = None
            if budget:
                dentro_budget = custo_total_global <= budget
                analise_budget = {
                    'budget_informado': budget,
                    'custo_total': round(custo_total_global, 2),
                    'dentro_budget': dentro_budget,
                    'saldo_disponivel': round(budget - custo_total_global, 2),
                    'percentual_utilizado': round(custo_total_global / budget * 100, 1)
                }
            
            # Preços sugeridos globais
            base_preco = max(custo_total_global, piso_antt_total_global)
            precos_sugeridos = {
                'preco_minimo': round(base_preco * 1.15, 2),
                'preco_ideal': round(base_preco * 1.25, 2),
                'preco_premium': round(base_preco * 1.35, 2)
            }
            
            # 4. RESULTADO FINAL
            resultado = {
                'success': True,
                'rotas': rotas_completas,
                'resumo': {
                    'num_rotas': len(rotas_completas),
                    'paradas_totais': sum(r['paradas_count'] for r in rotas_completas),
                    'distancia_total_km': round(distancia_total_global, 2),
                    'tempo_total_min': sum(r['tempo_total_min'] for r in rotas_completas),
                    'custo_operacional_total': round(custo_total_global, 2),
                    'piso_antt_total': round(piso_antt_total_global, 2),
                    'precos_sugeridos': precos_sugeridos
                },
                'veiculo': {
                    'tipo': veiculo,
                    'eixos': self._get_eixos_veiculo(veiculo)
                },
                'base': base,
                'algoritmo': resultado_ortools.get('algoritmo', 'OR-Tools VRP'),
                'analise_budget': analise_budget,
                'texto_formatado': self._formatar_texto(
                    rotas_completas, base, veiculo, custo_total_global,
                    piso_antt_total_global, distancia_total_global, analise_budget
                )
            }
            
            logger.info(f"Roteirização completa: {len(rotas_completas)} rotas, {distancia_total_global:.0f} km, R$ {custo_total_global:,.2f}")
            
            return resultado
            
        except Exception as e:
            logger.error(f"Erro na roteirização: {e}", exc_info=True)
            return {'success': False, 'error': str(e)}
    
    def _get_eixos_veiculo(self, veiculo: str) -> int:
        """Retorna número de eixos por tipo de veículo."""
        mapa = {
            'vuc': 2,
            'toco': 2,
            'truck': 3,
            '3/4': 2,
            'carreta': 6,
            'bitrem': 7,
            'rodotrem': 9
        }
        return mapa.get(veiculo.lower(), 6)
    
    def _formatar_texto(
        self,
        rotas: List[Dict],
        base: str,
        veiculo: str,
        custo_total: float,
        piso_total: float,
        distancia_total: float,
        budget: Optional[Dict]
    ) -> str:
        """Formata resultado como texto para exibição."""
        
        texto = f"""
╔══════════════════════════════════════════════════════════════════╗
║                    ROTEIRIZAÇÃO COMPLETA                          ║
╚══════════════════════════════════════════════════════════════════╝

📍 Base: {base}
🚛 Veículo: {veiculo.upper()}
📊 Total de Rotas: {len(rotas)}
📦 Total de Paradas: {sum(r['paradas_count'] for r in rotas)}
🛣️ Distância Total: {distancia_total:,.2f} km

════════════════════════════════════════════════════════════════════
"""
        
        for rota in rotas:
            texto += f"""
┌──────────────────────────────────────────────────────────────────┐
│ {rota['nome'].upper():^66} │
└──────────────────────────────────────────────────────────────────┘
📦 Paradas: {rota['paradas_count']}
🛣️ Distância: {rota['distancia_total_km']:,.2f} km
⏱️ Tempo: {rota['tempo_formatado']}
💰 Custo: R$ {rota['custos']['custo_operacional']:,.2f}
📋 Piso ANTT: R$ {rota['custos']['piso_antt']:,.2f}

📍 SEQUÊNCIA:
"""
            for p in rota['sequencia_otimizada']:
                ordem = p.get('ordem', 0)
                local = p.get('local', '')
                tipo = p.get('tipo', 'entrega').upper()
                dist_acum = p.get('distancia_acumulada_km', 0)
                chegada = p.get('horario_chegada', '')
                
                if ordem == 0:
                    texto += f"   {ordem}. 🏠 {local} (SAÍDA) → {chegada}\n"
                elif tipo == 'BASE':
                    texto += f"   {ordem}. 🏠 {local} (RETORNO) → {chegada}\n"
                else:
                    texto += f"   {ordem}. 📦 {local}\n"
                    texto += f"      └─ {dist_acum:.1f} km | {chegada}\n"
            
            texto += f"""
🗺️ Google Maps: {rota['link_google_maps']}
"""
        
        texto += f"""
════════════════════════════════════════════════════════════════════
                         RESUMO FINANCEIRO
════════════════════════════════════════════════════════════════════

💰 Custo Operacional Total: R$ {custo_total:,.2f}
📋 Piso ANTT Total: R$ {piso_total:,.2f}

💲 PREÇOS SUGERIDOS (sobre maior valor):
   • Mínimo (+15%): R$ {max(custo_total, piso_total) * 1.15:,.2f}
   • Ideal (+25%): R$ {max(custo_total, piso_total) * 1.25:,.2f}
   • Premium (+35%): R$ {max(custo_total, piso_total) * 1.35:,.2f}
"""
        
        if budget:
            status = "✅ DENTRO" if budget['dentro_budget'] else "❌ EXCEDE"
            texto += f"""
💼 ANÁLISE DE BUDGET:
   • Budget: R$ {budget['budget_informado']:,.2f}
   • Custo: R$ {budget['custo_total']:,.2f}
   • Status: {status}
   • Utilização: {budget['percentual_utilizado']:.1f}%
   • Saldo: R$ {budget['saldo_disponivel']:,.2f}
"""
        
        texto += """
════════════════════════════════════════════════════════════════════
"""
        
        return texto


# ============================================================================
# COMPATIBILIDADE COM API ANTIGA
# ============================================================================

class RoteirizadorCompleto(RoteirizadorCompletoV2):
    """
    Alias para manter compatibilidade com código existente.
    Herda de RoteirizadorCompletoV2 que usa OR-Tools.
    """
    pass