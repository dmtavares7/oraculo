#!/usr/bin/env python3
"""
Módulo de Cálculo de Custo Operacional
Calcula custos detalhados de operação de transporte rodoviário
Conforme PRD - Oráculo Logístico
"""

from typing import Dict, Optional, List
from loguru import logger
from dataclasses import dataclass, field


@dataclass
class ParametrosVeiculo:
    """Parâmetros de configuração por tipo de veículo"""
    eixos: int
    consumo_km_l: float  # Consumo em km por litro
    capacidade_kg: int
    capacidade_m3: float  # Capacidade de volume em m³
    restricoes_acesso: List[str]  # Restrições de acesso (ex: ["centro_urbano", "ruas_estreitas"])
    custo_fixo_mensal: float = 0.0  # Custo fixo mensal (opcional)


# Tabela de parâmetros por veículo conforme PRD
# Capacidades de volume (m³) baseadas em dimensões típicas de baú
PARAMETROS_VEICULOS = {
    'vuc': ParametrosVeiculo(
        eixos=2, consumo_km_l=9.0, capacidade_kg=3500, capacidade_m3=12.0,
        restricoes_acesso=[]  # VUC tem boa acessibilidade
    ),
    '3/4': ParametrosVeiculo(
        eixos=2, consumo_km_l=8.0, capacidade_kg=5000, capacidade_m3=18.0,
        restricoes_acesso=[]
    ),
    'toco': ParametrosVeiculo(
        eixos=2, consumo_km_l=6.0, capacidade_kg=8000, capacidade_m3=25.0,
        restricoes_acesso=["centro_urbano_estreito"]
    ),
    'truck': ParametrosVeiculo(
        eixos=3, consumo_km_l=4.0, capacidade_kg=14000, capacidade_m3=60.0,
        restricoes_acesso=["centro_urbano_estreito", "ruas_estreitas"]
    ),
    'carreta': ParametrosVeiculo(
        eixos=6, consumo_km_l=2.8, capacidade_kg=25000, capacidade_m3=91.0,
        restricoes_acesso=["centro_urbano", "ruas_estreitas", "acesso_dificil"]
    ),
    'bitrem': ParametrosVeiculo(
        eixos=7, consumo_km_l=2.2, capacidade_kg=37000, capacidade_m3=140.0,
        restricoes_acesso=["centro_urbano", "ruas_estreitas", "acesso_dificil", "viadutos_baixos"]
    ),
    'rodotrem': ParametrosVeiculo(
        eixos=9, consumo_km_l=2.0, capacidade_kg=50000, capacidade_m3=180.0,
        restricoes_acesso=["centro_urbano", "ruas_estreitas", "acesso_dificil", "viadutos_baixos", "rotas_urbanas"]
    ),
    # Aliases
    'bitruck': ParametrosVeiculo(
        eixos=3, consumo_km_l=4.0, capacidade_kg=14000, capacidade_m3=60.0,
        restricoes_acesso=["centro_urbano_estreito", "ruas_estreitas"]
    ),
    'utilitario': ParametrosVeiculo(
        eixos=2, consumo_km_l=9.0, capacidade_kg=1000, capacidade_m3=5.0,
        restricoes_acesso=[]
    ),
}


@dataclass
class ParametrosCusto:
    """Parâmetros de custo para cálculo"""
    preco_diesel: float = 6.50  # Preço do diesel por litro (R$)
    custo_medio_eixo_pedagio: float = 15.0  # Custo médio por eixo no pedágio (R$)
    diaria_motorista: float = 200.0  # Diária do motorista (R$)
    taxa_manutencao_km: float = 0.45  # Taxa de manutenção por km (R$)
    taxa_depreciacao_km: float = 0.25  # Taxa de depreciação por km (R$)
    taxa_outros_km: float = 0.30  # Taxa de outros custos por km (R$)
    km_por_dia_motorista: float = 500.0  # KM por dia de trabalho do motorista


class CustoOperacionalCalculator:
    """Calculadora de custo operacional de transporte rodoviário"""
    
    def __init__(self, parametros: Optional[ParametrosCusto] = None):
        """
        Inicializa a calculadora
        
        Args:
            parametros: Parâmetros de custo (usa padrões se não fornecido)
        """
        self.parametros = parametros or ParametrosCusto()
        logger.info("Custo Operacional Calculator inicializado")
    
    def get_parametros_veiculo(self, tipo_veiculo: str) -> ParametrosVeiculo:
        """
        Retorna parâmetros do veículo
        
        Args:
            tipo_veiculo: Tipo do veículo (vuc, toco, truck, carreta, etc.)
        
        Returns:
            ParametrosVeiculo do veículo ou default (truck)
        """
        tipo_lower = tipo_veiculo.lower().strip()
        return PARAMETROS_VEICULOS.get(tipo_lower, PARAMETROS_VEICULOS['truck'])
    
    def calcular_custo_operacional(
        self,
        distancia_km: float,
        tipo_veiculo: str = 'carreta',
        tem_retorno_garantido: bool = False,
        preco_diesel: Optional[float] = None,
        diaria_motorista: Optional[float] = None
    ) -> Dict:
        """
        Calcula custo operacional detalhado de uma rota
        
        Args:
            distancia_km: Distância da rota em km
            tipo_veiculo: Tipo do veículo
            tem_retorno_garantido: Se tem retorno com carga garantido
            preco_diesel: Preço do diesel (usa padrão se não fornecido)
            diaria_motorista: Diária do motorista (usa padrão se não fornecido)
        
        Returns:
            Dict com breakdown detalhado de custos
        """
        # Obtém parâmetros do veículo
        veiculo = self.get_parametros_veiculo(tipo_veiculo)
        
        # Usa parâmetros fornecidos ou padrões
        preco_diesel = preco_diesel or self.parametros.preco_diesel
        diaria_motorista = diaria_motorista or self.parametros.diaria_motorista
        
        # Calcula km total (ida + volta se não tem retorno)
        if tem_retorno_garantido:
            km_total = distancia_km
        else:
            km_total = distancia_km * 2  # Ida + volta vazia
        
        # 1. COMBUSTÍVEL
        litros_necessarios = km_total / veiculo.consumo_km_l
        custo_combustivel = litros_necessarios * preco_diesel
        
        # 2. PEDÁGIO
        # Estimativa: 1 praça de pedágio a cada 70 km
        num_pracas = int(km_total / 70) + 1  # +1 para garantir pelo menos 1
        custo_pedagio = num_pracas * veiculo.eixos * self.parametros.custo_medio_eixo_pedagio
        
        # 3. MOTORISTA
        dias_viagem = km_total / self.parametros.km_por_dia_motorista
        custo_motorista = dias_viagem * diaria_motorista
        
        # 4. MANUTENÇÃO
        custo_manutencao = km_total * self.parametros.taxa_manutencao_km
        
        # 5. DEPRECIAÇÃO
        custo_depreciacao = km_total * self.parametros.taxa_depreciacao_km
        
        # 6. OUTROS (alimentação, pernoite, etc.)
        custo_outros = km_total * self.parametros.taxa_outros_km
        
        # CUSTO TOTAL
        custo_total = (
            custo_combustivel +
            custo_pedagio +
            custo_motorista +
            custo_manutencao +
            custo_depreciacao +
            custo_outros
        )
        
        # Monta resultado detalhado
        resultado = {
            'success': True,
            'distancia_km': round(distancia_km, 2),
            'km_total': round(km_total, 2),
            'tem_retorno_garantido': tem_retorno_garantido,
            'tipo_veiculo': tipo_veiculo,
            'parametros_veiculo': {
                'eixos': veiculo.eixos,
                'consumo_km_l': veiculo.consumo_km_l,
                'capacidade_kg': veiculo.capacidade_kg,
                'capacidade_m3': veiculo.capacidade_m3
            },
            'breakdown': {
                'combustivel': {
                    'litros': round(litros_necessarios, 2),
                    'preco_litro': round(preco_diesel, 2),
                    'custo_total': round(custo_combustivel, 2)
                },
                'pedagio': {
                    'num_pracas': num_pracas,
                    'eixos': veiculo.eixos,
                    'custo_por_eixo': self.parametros.custo_medio_eixo_pedagio,
                    'custo_total': round(custo_pedagio, 2)
                },
                'motorista': {
                    'dias_viagem': round(dias_viagem, 2),
                    'diaria': round(diaria_motorista, 2),
                    'custo_total': round(custo_motorista, 2)
                },
                'manutencao': {
                    'km_total': round(km_total, 2),
                    'taxa_km': self.parametros.taxa_manutencao_km,
                    'custo_total': round(custo_manutencao, 2)
                },
                'depreciacao': {
                    'km_total': round(km_total, 2),
                    'taxa_km': self.parametros.taxa_depreciacao_km,
                    'custo_total': round(custo_depreciacao, 2)
                },
                'outros': {
                    'km_total': round(km_total, 2),
                    'taxa_km': self.parametros.taxa_outros_km,
                    'custo_total': round(custo_outros, 2)
                }
            },
            'custo_total': round(custo_total, 2),
            'custo_por_km': round(custo_total / distancia_km, 2) if distancia_km > 0 else 0
        }
        
        logger.info(
            f"Custo operacional calculado: R$ {custo_total:.2f} "
            f"para {distancia_km} km ({tipo_veiculo})"
        )
        
        return resultado
    
    def calcular_precos_sugeridos(
        self,
        custo_operacional: float,
        piso_antt: float
    ) -> Dict:
        """
        Calcula preços sugeridos baseados no PISO ANTT (não no custo operacional)
        
        REGRA CRÍTICA: A margem é calculada sobre o PISO ANTT, não sobre o custo operacional.
        Isso garante conformidade legal (nunca abaixo do mínimo) e lucro real.
        
        Args:
            custo_operacional: Custo operacional total (usado apenas para referência)
            piso_antt: Piso mínimo ANTT (BASE para cálculo de preços)
        
        Returns:
            Dict com preços sugeridos baseados no Piso ANTT
        """
        # BASE = PISO ANTT (mínimo legal irredutível)
        # Preço Mínimo = Piso ANTT + 15% (margem mínima sobre o piso)
        preco_minimo = piso_antt * 1.15
        
        # Preço Ideal = Piso ANTT + 25% (margem ideal sobre o piso)
        preco_ideal = piso_antt * 1.25
        
        # Preço Premium = Piso ANTT + 35% (margem premium sobre o piso)
        preco_premium = piso_antt * 1.35
        
        # Margem de eficiência (diferença entre piso e custo - lucro interno)
        margem_eficiencia = piso_antt - custo_operacional if piso_antt > custo_operacional else 0
        percentual_eficiencia = (margem_eficiencia / custo_operacional * 100) if custo_operacional > 0 else 0
        
        return {
            'preco_minimo': round(preco_minimo, 2),
            'preco_ideal': round(preco_ideal, 2),
            'preco_premium': round(preco_premium, 2),
            'margem_minimo': 15.0,  # Margem sobre piso ANTT
            'margem_ideal': 25.0,   # Margem sobre piso ANTT
            'margem_premium': 35.0, # Margem sobre piso ANTT
            'base_calculo': 'piso_antt',  # Indica que a base é o piso ANTT
            'margem_eficiencia': round(margem_eficiencia, 2),  # Lucro interno (piso - custo)
            'percentual_eficiencia': round(percentual_eficiencia, 2)  # % de eficiência
        }

