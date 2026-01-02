#!/usr/bin/env python3
"""
Módulo de Precificação de Rotas
Calcula custo frota própria (com rateio) e precificação spot
Compara frota vs terceiro para tomada de decisão
"""

from typing import Dict, Optional
from loguru import logger

from custo_operacional import CustoOperacionalCalculator, PARAMETROS_VEICULOS
from antt_calculator import ANTTCalculator


class Precificador:
    """Precificador de rotas com rateio de custos fixos"""
    
    def __init__(
        self,
        custo_calc: CustoOperacionalCalculator,
        antt_calc: ANTTCalculator,
        custo_fixo_mensal_frota: float = 150000.0,
        km_rodados_mes_frota: float = 50000.0
    ):
        """
        Inicializa o precificador
        
        Args:
            custo_calc: Calculadora de custo operacional
            antt_calc: Calculadora de piso ANTT
            custo_fixo_mensal_frota: Custo fixo mensal total da frota (R$)
            km_rodados_mes_frota: KM rodados no mês pela frota
        """
        self.custo_calc = custo_calc
        self.antt_calc = antt_calc
        self.custo_fixo_mensal_frota = custo_fixo_mensal_frota
        self.km_rodados_mes_frota = km_rodados_mes_frota
        self.custo_fixo_por_km = custo_fixo_mensal_frota / km_rodados_mes_frota if km_rodados_mes_frota > 0 else 0
        
        logger.info(
            f"Precificador inicializado: "
            f"Custo fixo/km = R$ {self.custo_fixo_por_km:.2f} "
            f"(R$ {custo_fixo_mensal_frota:,.0f} / {km_rodados_mes_frota:,.0f} km)"
        )
    
    def calcular_custo_frota_propria(
        self,
        distancia_km: float,
        tipo_veiculo: str = 'carreta',
        tem_retorno_garantido: bool = False,
        preco_diesel: Optional[float] = None,
        diaria_motorista: Optional[float] = None
    ) -> Dict:
        """
        Calcula custo real da frota própria incluindo rateio de custos fixos
        
        Args:
            distancia_km: Distância total da rota em km
            tipo_veiculo: Tipo de veículo
            tem_retorno_garantido: Se tem retorno com carga garantido
            preco_diesel: Preço do diesel (usa padrão se não fornecido)
            diaria_motorista: Diária do motorista (usa padrão se não fornecido)
        
        Returns:
            Dict com breakdown de custos incluindo rateio
        """
        # Calcula custo operacional (variável)
        custo_result = self.custo_calc.calcular_custo_operacional(
            distancia_km=distancia_km,
            tipo_veiculo=tipo_veiculo,
            tem_retorno_garantido=tem_retorno_garantido,
            preco_diesel=preco_diesel,
            diaria_motorista=diaria_motorista
        )
        
        if not custo_result.get('success'):
            return {
                'success': False,
                'error': custo_result.get('error', 'Erro ao calcular custo operacional')
            }
        
        # Calcula rateio de custos fixos
        rateio_fixo = self.custo_fixo_por_km * distancia_km
        
        # Custo total = custo variável + rateio fixo
        custo_total = custo_result['custo_total'] + rateio_fixo
        
        return {
            'success': True,
            'combustivel': custo_result['breakdown']['combustivel']['custo_total'],
            'motorista': custo_result['breakdown']['motorista']['custo_total'],
            'pedagio': custo_result['breakdown']['pedagio']['custo_total'],
            'manutencao': custo_result['breakdown']['manutencao']['custo_total'],
            'depreciacao': custo_result['breakdown']['depreciacao']['custo_total'],
            'outros': custo_result['breakdown']['outros']['custo_total'],
            'rateio_fixo': round(rateio_fixo, 2),
            'total': round(custo_total, 2),
            'custo_por_km': round(custo_total / distancia_km, 2) if distancia_km > 0 else 0,
            'breakdown_detalhado': custo_result['breakdown']
        }
    
    def precificar_spot(
        self,
        distancia_km: float,
        tipo_veiculo: str = 'carreta',
        tem_retorno_vazio: bool = True,
        tipo_carga: str = 'geral'
    ) -> Dict:
        """
        Precifica para mercado spot (baseado em piso ANTT + margem)
        
        Args:
            distancia_km: Distância total da rota
            tipo_veiculo: Tipo de veículo
            tem_retorno_vazio: Se há retorno vazio
            tipo_carga: Tipo de carga
        
        Returns:
            Dict com preços sugeridos para spot
        """
        # Obtém número de eixos do veículo
        veiculo = PARAMETROS_VEICULOS.get(tipo_veiculo.lower(), PARAMETROS_VEICULOS['carreta'])
        numero_eixos = veiculo.eixos
        
        # Calcula piso ANTT
        piso_result = self.antt_calc.calculate_piso_antt(
            distancia_km=distancia_km,
            numero_eixos=numero_eixos,
            tem_retorno_vazio=tem_retorno_vazio,
            tipo_carga=tipo_carga
        )
        
        if not piso_result.get('success'):
            return {
                'success': False,
                'error': piso_result.get('error', 'Erro ao calcular piso ANTT')
            }
        
        piso_antt = piso_result['piso_minimo']
        
        # Preços baseados em margem sobre piso ANTT
        preco_minimo = piso_antt * 1.15  # Margem 15%
        preco_ideal = piso_antt * 1.25  # Margem 25%
        preco_premium = piso_antt * 1.35  # Margem 35%
        
        # Estimativa de preço médio de mercado (piso + 30%)
        preco_medio_mercado = piso_antt * 1.30
        
        return {
            'success': True,
            'piso_antt': round(piso_antt, 2),
            'preco_minimo': round(preco_minimo, 2),
            'preco_ideal': round(preco_ideal, 2),
            'preco_premium': round(preco_premium, 2),
            'preco_medio_mercado': round(preco_medio_mercado, 2)
        }
    
    def comparar_frota_spot(
        self,
        distancia_km: float,
        tipo_veiculo: str = 'carreta',
        tem_retorno_garantido: bool = False,
        tem_retorno_vazio: bool = True,
        tipo_carga: str = 'geral',
        preco_diesel: Optional[float] = None,
        diaria_motorista: Optional[float] = None,
        frota_disponivel: bool = True
    ) -> Dict:
        """
        Compara custo frota própria vs spot e recomenda melhor opção
        
        Args:
            distancia_km: Distância total da rota
            tipo_veiculo: Tipo de veículo
            tem_retorno_garantido: Se tem retorno com carga garantido
            tem_retorno_vazio: Se há retorno vazio (para piso ANTT)
            tipo_carga: Tipo de carga
            preco_diesel: Preço do diesel
            diaria_motorista: Diária do motorista
            frota_disponivel: Se a frota está disponível
        
        Returns:
            Dict com comparativo e recomendação
        """
        # Calcula custo frota própria
        custo_frota = self.calcular_custo_frota_propria(
            distancia_km=distancia_km,
            tipo_veiculo=tipo_veiculo,
            tem_retorno_garantido=tem_retorno_garantido,
            preco_diesel=preco_diesel,
            diaria_motorista=diaria_motorista
        )
        
        if not custo_frota.get('success'):
            return {
                'success': False,
                'error': custo_frota.get('error')
            }
        
        # Calcula precificação spot
        precificacao_spot = self.precificar_spot(
            distancia_km=distancia_km,
            tipo_veiculo=tipo_veiculo,
            tem_retorno_vazio=tem_retorno_vazio,
            tipo_carga=tipo_carga
        )
        
        if not precificacao_spot.get('success'):
            return {
                'success': False,
                'error': precificacao_spot.get('error')
            }
        
        custo_frota_total = custo_frota['total']
        spot_minimo = precificacao_spot['piso_antt']
        spot_medio = precificacao_spot['preco_medio_mercado']
        
        # Calcula economia
        economia_frota = spot_minimo - custo_frota_total
        economia_percentual = (economia_frota / spot_minimo * 100) if spot_minimo > 0 else 0
        
        # Regras de decisão
        recomendacao = self._determinar_recomendacao(
            custo_frota=custo_frota_total,
            spot_minimo=spot_minimo,
            spot_medio=spot_medio,
            frota_disponivel=frota_disponivel
        )
        
        return {
            'success': True,
            'custo_frota': round(custo_frota_total, 2),
            'custo_spot_minimo': round(spot_minimo, 2),
            'custo_spot_medio': round(spot_medio, 2),
            'economia_frota': round(economia_frota, 2),
            'economia_percentual': round(economia_percentual, 2),
            'recomendacao': recomendacao['acao'],
            'justificativa': recomendacao['justificativa'],
            'breakdown_frota': {
                'combustivel': custo_frota['combustivel'],
                'motorista': custo_frota['motorista'],
                'pedagio': custo_frota['pedagio'],
                'manutencao': custo_frota['manutencao'],
                'depreciacao': custo_frota['depreciacao'],
                'outros': custo_frota['outros'],
                'rateio_fixo': custo_frota['rateio_fixo']
            },
            'precificacao_spot': precificacao_spot
        }
    
    def _determinar_recomendacao(
        self,
        custo_frota: float,
        spot_minimo: float,
        spot_medio: float,
        frota_disponivel: bool
    ) -> Dict:
        """
        Determina recomendação baseada em regras de negócio
        
        Returns:
            Dict com ação e justificativa
        """
        # Regra 1: Frota indisponível
        if not frota_disponivel:
            return {
                'acao': 'TERCEIRIZAR',
                'justificativa': 'Frota não disponível. Recomenda-se terceirizar.'
            }
        
        # Regra 2: Custo frota < spot mínimo × 0.9 (economia > 10%)
        if custo_frota < spot_minimo * 0.9:
            economia = spot_minimo - custo_frota
            economia_pct = (economia / spot_minimo * 100) if spot_minimo > 0 else 0
            return {
                'acao': 'USAR_FROTA',
                'justificativa': f'Frota própria é mais econômica. Economia de R$ {economia:,.2f} ({economia_pct:.1f}%) em relação ao spot mínimo.'
            }
        
        # Regra 3: Custo frota > spot médio
        if custo_frota > spot_medio:
            diferenca = custo_frota - spot_medio
            diferenca_pct = (diferenca / spot_medio * 100) if spot_medio > 0 else 0
            return {
                'acao': 'TERCEIRIZAR',
                'justificativa': f'Frota própria é mais cara que o mercado. Diferença de R$ {diferenca:,.2f} ({diferenca_pct:.1f}%) em relação ao spot médio.'
            }
        
        # Regra 4: Entre spot mínimo e médio - avaliar
        if spot_minimo <= custo_frota <= spot_medio:
            if custo_frota <= spot_minimo * 1.1:
                return {
                    'acao': 'USAR_FROTA',
                    'justificativa': f'Custo frota próximo do spot mínimo. Recomenda-se usar frota própria se disponível.'
                }
            else:
                return {
                    'acao': 'AVALIAR',
                    'justificativa': f'Custo frota entre spot mínimo e médio. Avaliar caso a caso considerando urgência, cliente e retorno.'
                }
        
        # Fallback
        return {
            'acao': 'AVALIAR',
            'justificativa': 'Avaliar caso a caso considerando todos os fatores.'
        }

