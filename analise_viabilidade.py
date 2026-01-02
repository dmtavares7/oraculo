#!/usr/bin/env python3
"""
Módulo de Análise de Viabilidade de Frete
Analisa viabilidade de frete e retorna decisão clara (🟢🟡🔴)
Conforme PRD - Oráculo Logístico
"""

from typing import Dict, Optional
from loguru import logger

from custo_operacional import CustoOperacionalCalculator
from antt_calculator import ANTTCalculator


class AnaliseViabilidade:
    """Analisador de viabilidade de frete"""
    
    def __init__(self):
        """Inicializa o analisador"""
        self.custo_calc = CustoOperacionalCalculator()
        self.antt_calc = ANTTCalculator()
        logger.info("Analisador de Viabilidade inicializado")
    
    def analisar_frete(
        self,
        origem: str,
        destino: str,
        distancia_km: Optional[float] = None,
        tipo_veiculo: str = 'carreta',
        preco_oferecido: Optional[float] = None,
        tem_retorno_garantido: bool = False,
        peso_kg: Optional[float] = None,
        google_maps_client=None
    ) -> Dict:
        """
        Analisa viabilidade de um frete individual
        
        Args:
            origem: Cidade/UF de origem
            destino: Cidade/UF de destino
            distancia_km: Distância em km (calcula via Google Maps se não fornecido)
            tipo_veiculo: Tipo do veículo
            preco_oferecido: Preço oferecido pelo cliente (opcional)
            tem_retorno_garantido: Se tem retorno com carga garantido
            peso_kg: Peso da carga em kg (opcional)
            google_maps_client: Cliente Google Maps (opcional, para calcular distância)
        
        Returns:
            Dict com análise completa e decisão
        """
        try:
            # 1. Calcula distância se não fornecida
            if distancia_km is None:
                if google_maps_client:
                    route_data = google_maps_client.calculate_distance(origem, destino)
                    if route_data.get('success'):
                        distancia_km = route_data.get('distance_km', 0)
                    else:
                        return {
                            'success': False,
                            'error': f"Erro ao calcular distância: {route_data.get('error')}"
                        }
                else:
                    return {
                        'success': False,
                        'error': 'Distância não fornecida e Google Maps não disponível'
                    }
            
            # 2. Obtém parâmetros do veículo
            veiculo_params = self.custo_calc.get_parametros_veiculo(tipo_veiculo)
            
            # 3. Calcula custo operacional
            custo_result = self.custo_calc.calcular_custo_operacional(
                distancia_km=distancia_km,
                tipo_veiculo=tipo_veiculo,
                tem_retorno_garantido=tem_retorno_garantido
            )
            
            if not custo_result.get('success'):
                return {
                    'success': False,
                    'error': f"Erro ao calcular custo operacional: {custo_result.get('error')}"
                }
            
            custo_operacional = custo_result['custo_total']
            
            # 4. Calcula piso ANTT (usa calculadora oficial se disponível)
            piso_antt_result = self.antt_calc.calculate_piso_antt(
                distancia_km=distancia_km,
                numero_eixos=veiculo_params.eixos,
                tem_retorno_vazio=not tem_retorno_garantido,
                tipo_carga='geral'  # Pode ser expandido para aceitar tipo_carga como parâmetro
            )
            
            piso_antt = piso_antt_result['piso_minimo']
            
            # 5. Calcula preços sugeridos
            precos_sugeridos = self.custo_calc.calcular_precos_sugeridos(
                custo_operacional=custo_operacional,
                piso_antt=piso_antt
            )
            
            # 6. Analisa margem e decisão
            # REGRA CRÍTICA: Margem é calculada sobre o PISO ANTT, não sobre o custo operacional
            # Isso garante conformidade legal e lucro real
            if preco_oferecido is not None:
                # Margem sobre Piso ANTT (base legal)
                margem_sobre_piso = ((preco_oferecido - piso_antt) / piso_antt) * 100 if piso_antt > 0 else 0
                # Margem sobre custo (para referência interna)
                margem_sobre_custo = ((preco_oferecido - custo_operacional) / custo_operacional) * 100 if custo_operacional > 0 else 0
                # Usa margem sobre piso como principal
                margem = margem_sobre_piso
                diferenca = preco_oferecido - piso_antt  # Diferença em relação ao piso
                # Margem de eficiência (lucro interno: piso - custo)
                margem_eficiencia = piso_antt - custo_operacional if piso_antt > custo_operacional else 0
            else:
                margem = None
                diferenca = None
                margem_sobre_custo = None
                margem_eficiencia = None
            
            # 7. Determina decisão conforme regras do PRD
            decisao = self._determinar_decisao(
                preco_oferecido=preco_oferecido,
                custo_operacional=custo_operacional,
                piso_antt=piso_antt,
                margem=margem
            )
            
            # 8. Monta resposta formatada
            resposta_formatada = self._formatar_resposta(
                origem=origem,
                destino=destino,
                distancia_km=distancia_km,
                custo_operacional=custo_operacional,
                piso_antt=piso_antt,
                preco_oferecido=preco_oferecido,
                decisao=decisao,
                precos_sugeridos=precos_sugeridos,
                custo_result=custo_result
            )
            
            return {
                'success': True,
                'origem': origem,
                'destino': destino,
                'distancia_km': round(distancia_km, 2),
                'tipo_veiculo': tipo_veiculo,
                'custo_operacional': round(custo_operacional, 2),
                'piso_antt': round(piso_antt, 2),
                'preco_oferecido': round(preco_oferecido, 2) if preco_oferecido else None,
                'margem_percentual': round(margem, 2) if margem is not None else None,  # Margem sobre Piso ANTT
                'margem_sobre_custo': round(margem_sobre_custo, 2) if 'margem_sobre_custo' in locals() and margem_sobre_custo is not None else None,
                'margem_eficiencia': round(margem_eficiencia, 2) if 'margem_eficiencia' in locals() and margem_eficiencia is not None else None,
                'diferenca': round(diferenca, 2) if diferenca is not None else None,  # Diferença em relação ao piso
                'decisao': decisao,
                'precos_sugeridos': precos_sugeridos,
                'custo_breakdown': custo_result['breakdown'],
                'piso_antt_detalhes': piso_antt_result,
                'resposta_formatada': resposta_formatada
            }
            
        except Exception as e:
            logger.error(f"Erro ao analisar frete: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    def _determinar_decisao(
        self,
        preco_oferecido: Optional[float],
        custo_operacional: float,
        piso_antt: float,
        margem: Optional[float]
    ) -> Dict:
        """
        Determina decisão conforme regras do PRD
        
        Returns:
            Dict com decisão, emoji e justificativa
        """
        # Se não tem preço oferecido, retorna apenas análise
        if preco_oferecido is None:
            return {
                'status': 'ANALISE',
                'emoji': '📊',
                'texto': 'ANÁLISE',
                'justificativa': 'Preço não informado. Use os preços sugeridos como referência.'
            }
        
        # REGRA CRÍTICA: Margem é calculada sobre PISO ANTT (não sobre custo operacional)
        # Isso garante conformidade legal e lucro real
        
        # Regra 1: Preço < Piso ANTT = ILEGAL (nunca pode cobrar abaixo)
        if preco_oferecido < piso_antt:
            return {
                'status': 'RECUSAR',
                'emoji': '🔴',
                'texto': 'RECUSAR - ILEGAL',
                'justificativa': f'Preço abaixo do piso mínimo ANTT (R$ {piso_antt:.2f}). Operação ilegal - risco de multa.'
            }
        
        # Regra 2: Preço < Custo Operacional = PREJUÍZO REAL
        # Mesmo que esteja acima do piso, se está abaixo do custo, há prejuízo
        if preco_oferecido < custo_operacional:
            diferenca = preco_oferecido - custo_operacional
            return {
                'status': 'RECUSAR',
                'emoji': '🔴',
                'texto': 'RECUSAR - PREJUÍZO',
                'justificativa': f'Prejuízo de R$ {abs(diferenca):.2f}. Abaixo do custo operacional (R$ {custo_operacional:.2f}).'
            }
        
        # Regra 3: Margem sobre Piso ANTT < 0% = ILEGAL (já coberto acima, mas mantém para clareza)
        if margem is not None and margem < 0:
            return {
                'status': 'RECUSAR',
                'emoji': '🔴',
                'texto': 'RECUSAR - ILEGAL',
                'justificativa': f'Preço abaixo do piso mínimo ANTT. Operação ilegal.'
            }
        
        # Regra 4: Margem sobre Piso ANTT 0-5% = MÍNIMO LEGAL (apenas no piso)
        if margem is not None and 0 <= margem < 5:
            return {
                'status': 'AVALIAR',
                'emoji': '🟡',
                'texto': 'AVALIAR - MÍNIMO',
                'justificativa': f'Margem muito apertada sobre piso ANTT ({margem:.1f}%). Apenas no mínimo legal. Avaliar cuidadosamente.'
            }
        
        # Regra 5: Margem sobre Piso ANTT 5-15% = APERTADO
        if margem is not None and 5 <= margem < 15:
            return {
                'status': 'AVALIAR',
                'emoji': '🟡',
                'texto': 'AVALIAR - APERTADO',
                'justificativa': f'Margem apertada sobre piso ANTT ({margem:.1f}%). Considerar negociação para melhorar margem.'
            }
        
        # Regra 6: Margem sobre Piso ANTT 15-25% = BOM
        if margem is not None and 15 <= margem < 25:
            return {
                'status': 'ACEITAR',
                'emoji': '🟢',
                'texto': 'ACEITAR - BOM',
                'justificativa': f'Margem boa sobre piso ANTT ({margem:.1f}%). Frete viável e legal.'
            }
        
        # Regra 7: Margem sobre Piso ANTT > 25% = EXCELENTE
        if margem is not None and margem >= 25:
            return {
                'status': 'ACEITAR',
                'emoji': '🟢',
                'texto': 'ACEITAR - EXCELENTE',
                'justificativa': f'Margem excelente sobre piso ANTT ({margem:.1f}%). Frete muito viável e lucrativo.'
            }
        
        # Fallback
        return {
            'status': 'ANALISE',
            'emoji': '📊',
            'texto': 'ANÁLISE',
            'justificativa': 'Análise realizada. Verifique os valores calculados.'
        }
    
    def _formatar_resposta(
        self,
        origem: str,
        destino: str,
        distancia_km: float,
        custo_operacional: float,
        piso_antt: float,
        preco_oferecido: Optional[float],
        decisao: Dict,
        precos_sugeridos: Dict,
        custo_result: Dict
    ) -> str:
        """
        Formata resposta conforme formato do PRD
        """
        lines = []
        
        # Cabeçalho
        lines.append(f"📍 {origem} → {destino} ({distancia_km:.0f} km)")
        lines.append("")
        
        # Custos
        lines.append(f"💰 Custo operacional: R$ {custo_operacional:,.2f}")
        lines.append(f"📋 Piso ANTT: R$ {piso_antt:,.2f}")
        
        if preco_oferecido:
            lines.append(f"💵 Oferta: R$ {preco_oferecido:,.2f}")
        else:
            lines.append("💵 Oferta: Não informada")
        
        lines.append("")
        
        # Decisão
        lines.append(f"{decisao['emoji']} {decisao['texto']}")
        lines.append(decisao['justificativa'])
        
        # Preços sugeridos (baseados em margem sobre PISO ANTT)
        if preco_oferecido is None or preco_oferecido < precos_sugeridos['preco_minimo']:
            lines.append("")
            lines.append("💡 Preços sugeridos (baseados em margem sobre PISO ANTT):")
            lines.append(f"   ⚖️ Piso ANTT (base legal): R$ {piso_antt:,.2f}")
            lines.append(f"   📊 Mínimo (Piso + 15%): R$ {precos_sugeridos['preco_minimo']:,.2f}")
            lines.append(f"   ✅ Ideal (Piso + 25%): R$ {precos_sugeridos['preco_ideal']:,.2f}")
            lines.append(f"   🏆 Premium (Piso + 35%): R$ {precos_sugeridos['preco_premium']:,.2f}")
            if precos_sugeridos.get('margem_eficiencia', 0) > 0:
                lines.append(f"   💰 Margem de Eficiência (Piso - Custo): R$ {precos_sugeridos['margem_eficiencia']:,.2f} ({precos_sugeridos.get('percentual_eficiencia', 0):.1f}%)")
        
        return "\n".join(lines)
    
    def analisar_lote(
        self,
        rotas: list,
        tipo_veiculo: str = 'carreta',
        tem_retorno_garantido: bool = False,
        google_maps_client=None
    ) -> Dict:
        """
        Analisa lote de rotas
        
        Args:
            rotas: Lista de rotas. Cada rota pode ser:
                - Dict com 'origem', 'destino', 'preco' (opcional)
                - String no formato "origem→destino" ou "origem→destino|preco"
            tipo_veiculo: Tipo do veículo padrão
            tem_retorno_garantido: Se tem retorno garantido
            google_maps_client: Cliente Google Maps
        
        Returns:
            Dict com análise de todas as rotas
        """
        resultados = []
        erros = []
        total_rotas = len(rotas)
        
        logger.info(f"Iniciando análise de {total_rotas} rotas...")
        
        for idx, rota in enumerate(rotas):
            # Log de progresso a cada 10 rotas ou nas primeiras 5
            if (idx + 1) % 10 == 0 or (idx + 1) <= 5:
                logger.info(f"Processando rota {idx + 1}/{total_rotas}...")
            
            try:
                # Parse da rota
                tipo_veiculo_rota = tipo_veiculo  # Default
                
                if isinstance(rota, str):
                    # Formato: "origem→destino" ou "origem→destino|preco" ou "origem→destino|preco|tipo_veiculo"
                    if '|' in rota:
                        partes = rota.split('|')
                        rota_str = partes[0]
                        preco = float(partes[1].strip()) if len(partes) > 1 and partes[1].strip() else None
                        tipo_veiculo_rota = partes[2].strip() if len(partes) > 2 and partes[2].strip() else tipo_veiculo
                    else:
                        rota_str = rota
                        preco = None
                    
                    if '→' in rota_str:
                        origem, destino = rota_str.split('→', 1)
                        origem = origem.strip()
                        destino = destino.strip()
                    else:
                        origem, destino = rota_str.split('-', 1)
                        origem = origem.strip()
                        destino = destino.strip()
                elif isinstance(rota, dict):
                    origem = rota.get('origem', '')
                    destino = rota.get('destino', '')
                    preco = rota.get('preco')
                    # Tipo de veículo específico da rota (usa padrão se não fornecido)
                    tipo_veiculo_rota = rota.get('tipo_veiculo') or tipo_veiculo
                else:
                    erros.append(f"Rota {idx+1}: Formato inválido")
                    continue
                
                # Mapeia tipos de veículo (L, LS, etc) para nomes padrão
                tipo_veiculo_mapeado = self._mapear_tipo_veiculo(tipo_veiculo_rota)
                
                # Analisa frete
                resultado = self.analisar_frete(
                    origem=origem,
                    destino=destino,
                    tipo_veiculo=tipo_veiculo_mapeado,
                    preco_oferecido=preco,
                    tem_retorno_garantido=tem_retorno_garantido,
                    google_maps_client=google_maps_client
                )
                
                if resultado.get('success'):
                    resultados.append({
                        'rota': f"{origem} → {destino}",
                        'tipo_veiculo': tipo_veiculo_mapeado,  # Adiciona tipo de veículo usado
                        'distancia_km': resultado['distancia_km'],
                        'custo_operacional': resultado['custo_operacional'],
                        'piso_antt': resultado['piso_antt'],
                        'preco_oferecido': resultado.get('preco_oferecido'),
                        'margem_percentual': resultado.get('margem_percentual'),
                        'decisao': resultado['decisao'],
                        'preco_minimo': resultado['precos_sugeridos']['preco_minimo'],
                        'preco_ideal': resultado['precos_sugeridos']['preco_ideal']
                    })
                else:
                    erros.append(f"Rota {idx+1} ({origem}→{destino}): {resultado.get('error')}")
            
            except Exception as e:
                logger.error(f"Erro ao processar rota {idx+1}: {e}")
                erros.append(f"Rota {idx+1}: {str(e)}")
        
        # Formata tabela conforme PRD
        logger.info(f"Análise concluída: {len(resultados)} processadas, {len(erros)} erros")
        tabela_formatada = self._formatar_tabela_lote(resultados)
        insights = self._gerar_insights_lote(resultados)
        
        return {
            'success': True,
            'total_rotas': len(rotas),
            'processadas': len(resultados),
            'erros': len(erros),
            'resultados': resultados,
            'erros_detalhes': erros,
            'tabela_formatada': tabela_formatada,
            'insights': insights
        }
    
    def _mapear_tipo_veiculo(self, tipo: str) -> str:
        """
        Mapeia códigos de veículo (L, LS, etc) para nomes padrão do sistema
        
        Args:
            tipo: Tipo de veículo (pode ser código ou nome padrão)
        
        Returns:
            Nome padrão do tipo de veículo
        """
        tipo_upper = tipo.upper().strip()
        
        # Mapeamento de códigos para nomes padrão
        mapeamento = {
            'L': 'carreta',      # Carreta simples
            'LS': 'carreta',     # Carreta LS (mesmo tipo, apenas configuração diferente)
            'TRUCK': 'truck',
            'TOCO': 'toco',
            'VUC': 'vuc',
            'BITREM': 'bitrem',
            'RODOTREM': 'rodotrem',
            # Nomes padrão já corretos
            'CARRETA': 'carreta',
            'TUCK': 'truck',  # Typo comum
        }
        
        # Se já está no formato correto (lowercase), retorna
        tipo_lower = tipo.lower().strip()
        if tipo_lower in ['carreta', 'truck', 'toco', 'vuc', 'bitrem', 'rodotrem']:
            return tipo_lower
        
        # Mapeia código para nome padrão
        return mapeamento.get(tipo_upper, 'carreta')  # Default para carreta se não reconhecer
    
    def _formatar_tabela_lote(self, resultados: list) -> str:
        """
        Formata tabela de resultados conforme PRD, incluindo tipo de veículo
        """
        lines = []
        lines.append("| Rota | Veículo | KM | Custo | Piso ANTT | Mín 15% | Ideal 25% | Decisão |")
        lines.append("|------|---------|-----|-------|-----------|---------|-----------|---------|")
        
        for r in resultados:
            rota = r['rota']
            veiculo = r.get('tipo_veiculo', 'N/A').upper()
            km = f"{r['distancia_km']:.0f}"
            custo = f"R$ {r['custo_operacional']:,.0f}"
            piso = f"R$ {r['piso_antt']:,.0f}"
            minimo = f"R$ {r['preco_minimo']:,.0f}"
            ideal = f"R$ {r['preco_ideal']:,.0f}"
            decisao = r.get('decisao', {})
            if isinstance(decisao, dict):
                decisao_texto = decisao.get('texto', 'N/A')
            else:
                decisao_texto = str(decisao)
            
            lines.append(f"| {rota} | {veiculo} | {km} | {custo} | {piso} | {minimo} | {ideal} | {decisao_texto} |")
        
        return "\n".join(lines)
    
    def _gerar_insights_lote(self, resultados: list) -> Dict:
        """
        Gera insights automáticos baseado nos resultados do lote
        """
        if not resultados:
            return {}
        
        # Contadores (usa 'status' que é mais confiável que 'texto')
        # Quando não há preço oferecido, status é 'ANALISE', contamos como 'AVALIAR'
        aceitas = sum(1 for r in resultados if isinstance(r.get('decisao'), dict) and r.get('decisao', {}).get('status', '').upper() == 'ACEITAR')
        avaliar = sum(1 for r in resultados if isinstance(r.get('decisao'), dict) and r.get('decisao', {}).get('status', '').upper() in ['AVALIAR', 'ANALISE'])
        rejeitadas = sum(1 for r in resultados if isinstance(r.get('decisao'), dict) and r.get('decisao', {}).get('status', '').upper() == 'RECUSAR')
        
        # Top 5 mais lucrativas (por preço ideal)
        top_lucrativas = sorted(resultados, key=lambda x: x.get('preco_ideal', 0), reverse=True)[:5]
        
        # Rotas de atenção (abaixo do piso ANTT ou margem muito baixa sobre piso)
        rotas_atencao = []
        for r in resultados:
            preco_oferecido = r.get('preco_oferecido')
            piso_antt = r.get('piso_antt', 0)
            custo = r.get('custo_operacional', 0)
            
            # Verifica se está abaixo do piso ANTT (ILEGAL)
            if preco_oferecido and preco_oferecido < piso_antt:
                rotas_atencao.append({
                    'rota': r['rota'],
                    'motivo': f'⚠️ ILEGAL: Preço oferecido (R$ {preco_oferecido:,.0f}) abaixo do piso ANTT (R$ {piso_antt:,.0f})'
                })
            # Verifica se está abaixo do custo operacional (PREJUÍZO)
            elif preco_oferecido and preco_oferecido < custo:
                rotas_atencao.append({
                    'rota': r['rota'],
                    'motivo': f'❌ PREJUÍZO: Preço (R$ {preco_oferecido:,.0f}) abaixo do custo operacional (R$ {custo:,.0f})'
                })
            # Verifica margem sobre piso ANTT (margem muito baixa)
            elif preco_oferecido and piso_antt > 0:
                margem_sobre_piso = ((preco_oferecido - piso_antt) / piso_antt) * 100
                if margem_sobre_piso < 10:
                    rotas_atencao.append({
                        'rota': r['rota'],
                        'motivo': f'⚠️ Margem sobre piso ANTT muito baixa ({margem_sobre_piso:.1f}%)'
                    })
        
        # Análise por tipo de veículo
        veiculos_stats = {}
        for r in resultados:
            veiculo = r.get('tipo_veiculo', 'N/A').upper()
            if veiculo not in veiculos_stats:
                veiculos_stats[veiculo] = {
                    'count': 0,
                    'total_custo': 0,
                    'total_preco_ideal': 0,
                    'rotas': []
                }
            veiculos_stats[veiculo]['count'] += 1
            veiculos_stats[veiculo]['total_custo'] += r.get('custo_operacional', 0)
            veiculos_stats[veiculo]['total_preco_ideal'] += r.get('preco_ideal', 0)
            veiculos_stats[veiculo]['rotas'].append(r['rota'])
        
        # Estatísticas gerais
        total_custo = sum(r.get('custo_operacional', 0) for r in resultados)
        total_preco_ideal = sum(r.get('preco_ideal', 0) for r in resultados)
        media_custo = total_custo / len(resultados) if resultados else 0
        media_preco_ideal = total_preco_ideal / len(resultados) if resultados else 0
        
        return {
            'resumo': {
                'aceitas': aceitas,
                'avaliar': avaliar,
                'rejeitadas': rejeitadas,
                'total': len(resultados)
            },
            'top_lucrativas': [
                {
                    'rota': r['rota'],
                    'veiculo': r.get('tipo_veiculo', 'N/A').upper(),
                    'preco_ideal': r.get('preco_ideal', 0),
                    'piso_antt': r.get('piso_antt', 0),
                    'margem_estimada': ((r.get('preco_ideal', 0) - r.get('piso_antt', 0)) / r.get('piso_antt', 1)) * 100 if r.get('piso_antt', 0) > 0 else 0  # Margem sobre piso ANTT
                }
                for r in top_lucrativas
            ],
            'rotas_atencao': rotas_atencao,
            'analise_veiculos': {
                veiculo: {
                    'quantidade': stats['count'],
                    'custo_medio': stats['total_custo'] / stats['count'] if stats['count'] > 0 else 0,
                    'preco_ideal_medio': stats['total_preco_ideal'] / stats['count'] if stats['count'] > 0 else 0
                }
                for veiculo, stats in veiculos_stats.items()
            },
            'estatisticas': {
                'custo_total': total_custo,
                'preco_ideal_total': total_preco_ideal,
                'custo_medio': media_custo,
                'preco_ideal_medio': media_preco_ideal
            }
        }

