"""
Tabela de Coeficientes ANTT - Resolução 6.067 de 17/07/2025
Pisos Mínimos de Transporte Rodoviário de Carga

Fonte: https://anttlegis.antt.gov.br - RESOLUÇÃO Nº 6.067, DE 17 DE JULHO DE 2025
Atualização: Julho/2025

Uso: Substitui scraping da calculadora ANTT (evita rate limit)
"""

from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class CoeficientesANTT:
    """Coeficientes CCD e CC para cálculo do piso ANTT"""
    ccd: float  # Coeficiente de Custo de Deslocamento (R$/km)
    cc: float   # Custo de Carga e Descarga (R$)


# =============================================================================
# TABELA A - TRANSPORTE RODOVIÁRIO DE CARGA LOTAÇÃO
# =============================================================================
TABELA_A: Dict[int, Dict[int, CoeficientesANTT]] = {
    # Tipo 1: Granel sólido
    1: {
        2: CoeficientesANTT(3.7050, 426.61),
        3: CoeficientesANTT(4.6875, 519.67),
        4: CoeficientesANTT(5.3526, 565.14),
        5: CoeficientesANTT(6.0301, 615.26),
        6: CoeficientesANTT(6.7408, 663.07),
        7: CoeficientesANTT(7.3130, 753.88),
        9: CoeficientesANTT(8.2420, 808.17),
    },
    # Tipo 2: Granel líquido
    2: {
        2: CoeficientesANTT(3.7622, 433.79),
        3: CoeficientesANTT(4.7615, 531.46),
        4: CoeficientesANTT(5.5685, 607.41),
        5: CoeficientesANTT(6.1801, 639.41),
        6: CoeficientesANTT(6.8811, 684.54),
        7: CoeficientesANTT(7.4723, 780.59),
        9: CoeficientesANTT(8.4114, 837.65),
    },
    # Tipo 3: Frigorificada ou Aquecida
    3: {
        2: CoeficientesANTT(4.3393, 486.21),
        3: CoeficientesANTT(5.4569, 582.22),
        4: CoeficientesANTT(6.3427, 662.76),
        5: CoeficientesANTT(7.1099, 713.06),
        6: CoeficientesANTT(7.8970, 754.06),
        7: CoeficientesANTT(8.7884, 932.67),
        9: CoeficientesANTT(9.8648, 993.46),
    },
    # Tipo 4: Conteinerizada
    4: {
        3: CoeficientesANTT(4.7626, 540.34),
        4: CoeficientesANTT(5.2867, 547.03),
        5: CoeficientesANTT(5.9579, 595.41),
        6: CoeficientesANTT(6.6621, 641.42),
        7: CoeficientesANTT(7.3528, 764.84),
        9: CoeficientesANTT(8.1922, 794.47),
    },
    # Tipo 5: Carga Geral
    5: {
        2: CoeficientesANTT(3.6735, 417.95),
        3: CoeficientesANTT(4.6502, 509.43),
        4: CoeficientesANTT(5.3306, 559.08),
        5: CoeficientesANTT(6.0112, 610.08),
        6: CoeficientesANTT(6.7301, 660.12),
        7: CoeficientesANTT(7.3085, 752.64),
        9: CoeficientesANTT(8.2680, 815.30),
    },
    # Tipo 6: Neogranel
    6: {
        2: CoeficientesANTT(3.3436, 417.95),
        3: CoeficientesANTT(4.6495, 509.23),
        4: CoeficientesANTT(5.3428, 562.44),
        5: CoeficientesANTT(6.0021, 607.56),
        6: CoeficientesANTT(6.7230, 658.16),
        7: CoeficientesANTT(7.3493, 763.86),
        9: CoeficientesANTT(8.2608, 813.33),
    },
    # Tipo 7: Perigosa (granel sólido)
    7: {
        2: CoeficientesANTT(4.4311, 565.59),
        3: CoeficientesANTT(5.4135, 658.64),
        4: CoeficientesANTT(6.1264, 712.46),
        5: CoeficientesANTT(6.8039, 762.59),
        6: CoeficientesANTT(7.5146, 810.39),
        7: CoeficientesANTT(8.1156, 909.14),
        9: CoeficientesANTT(9.0751, 971.80),
    },
    # Tipo 8: Perigosa (granel líquido)
    8: {
        2: CoeficientesANTT(4.5003, 584.61),
        3: CoeficientesANTT(5.4995, 682.28),
        4: CoeficientesANTT(6.3232, 766.58),
        5: CoeficientesANTT(6.9348, 798.58),
        6: CoeficientesANTT(7.6358, 843.71),
        7: CoeficientesANTT(8.2559, 947.70),
        9: CoeficientesANTT(9.2254, 1013.12),
    },
    # Tipo 9: Perigosa (frigorificada ou aquecida)
    9: {
        2: CoeficientesANTT(4.9079, 588.72),
        3: CoeficientesANTT(6.0255, 684.73),
        4: CoeficientesANTT(6.9433, 776.13),
        5: CoeficientesANTT(7.7105, 826.43),
        6: CoeficientesANTT(8.4977, 867.42),
        7: CoeficientesANTT(9.4266, 1056.35),
        9: CoeficientesANTT(10.5426, 1128.02),
    },
    # Tipo 10: Perigosa (conteinerizada)
    10: {
        3: CoeficientesANTT(5.1110, 631.35),
        4: CoeficientesANTT(5.6828, 646.39),
        5: CoeficientesANTT(6.3540, 694.77),
        6: CoeficientesANTT(7.0582, 740.78),
        7: CoeficientesANTT(7.7778, 872.14),
        9: CoeficientesANTT(8.6476, 910.14),
    },
    # Tipo 11: Perigosa (carga geral)
    11: {
        2: CoeficientesANTT(4.0218, 508.96),
        3: CoeficientesANTT(4.9986, 600.44),
        4: CoeficientesANTT(5.7267, 658.44),
        5: CoeficientesANTT(6.4073, 709.44),
        6: CoeficientesANTT(7.1262, 759.49),
        7: CoeficientesANTT(7.7334, 859.94),
        9: CoeficientesANTT(8.7233, 930.97),
    },
    # Tipo 12: Carga Granel Pressurizada
    12: {
        5: CoeficientesANTT(6.3124, 692.89),
        6: CoeficientesANTT(7.0865, 758.14),
        9: CoeficientesANTT(8.7009, 934.37),
    },
}

# =============================================================================
# TABELA B - OPERAÇÕES COM CONTRATAÇÃO APENAS DO VEÍCULO AUTOMOTOR
# =============================================================================
TABELA_B: Dict[int, Dict[int, CoeficientesANTT]] = {
    # Tipo 1: Granel sólido
    1: {
        4: CoeficientesANTT(4.7938, 511.74),
        5: CoeficientesANTT(5.3348, 556.92),
        6: CoeficientesANTT(6.0208, 597.91),
        7: CoeficientesANTT(6.3960, 677.24),
        9: CoeficientesANTT(6.9782, 701.32),
    },
    # Tipo 2: Granel líquido
    2: {
        4: CoeficientesANTT(4.8560, 511.74),
        5: CoeficientesANTT(5.3970, 556.92),
        6: CoeficientesANTT(6.0829, 597.91),
        7: CoeficientesANTT(6.4582, 677.24),
        9: CoeficientesANTT(7.0404, 701.32),
    },
    # Tipo 3: Frigorificada ou Aquecida
    3: {
        4: CoeficientesANTT(5.5986, 558.42),
        5: CoeficientesANTT(6.2287, 603.60),
        6: CoeficientesANTT(7.0158, 644.60),
        7: CoeficientesANTT(7.4200, 731.86),
        9: CoeficientesANTT(8.1563, 764.31),
    },
    # Tipo 4: Conteinerizada
    4: {
        4: CoeficientesANTT(4.7938, 511.74),
        5: CoeficientesANTT(5.3348, 556.92),
        6: CoeficientesANTT(6.0208, 597.91),
        7: CoeficientesANTT(6.3960, 677.24),
        9: CoeficientesANTT(6.9782, 701.32),
    },
    # Tipo 5: Carga Geral
    5: {
        4: CoeficientesANTT(4.7938, 511.74),
        5: CoeficientesANTT(5.3348, 556.92),
        6: CoeficientesANTT(6.0208, 597.91),
        7: CoeficientesANTT(6.3960, 677.24),
        9: CoeficientesANTT(6.9782, 701.32),
    },
    # Tipo 6: Neogranel
    6: {
        4: CoeficientesANTT(4.7938, 511.74),
        5: CoeficientesANTT(5.3348, 556.92),
        6: CoeficientesANTT(6.0208, 597.91),
        7: CoeficientesANTT(6.3960, 677.24),
        9: CoeficientesANTT(6.9782, 701.32),
    },
    # Tipo 7: Perigosa (granel sólido)
    7: {
        4: CoeficientesANTT(5.5676, 659.06),
        5: CoeficientesANTT(6.1086, 704.25),
        6: CoeficientesANTT(6.7946, 745.24),
        7: CoeficientesANTT(7.1987, 832.50),
        9: CoeficientesANTT(7.8113, 864.95),
    },
    # Tipo 8: Perigosa (granel líquido)
    8: {
        4: CoeficientesANTT(5.6107, 670.91),
        5: CoeficientesANTT(6.1517, 716.09),
        6: CoeficientesANTT(6.8376, 757.08),
        7: CoeficientesANTT(7.2418, 844.35),
        9: CoeficientesANTT(7.8544, 876.79),
    },
    # Tipo 9: Perigosa (frigorificada ou aquecida)
    9: {
        4: CoeficientesANTT(6.1993, 671.79),
        5: CoeficientesANTT(6.8294, 716.97),
        6: CoeficientesANTT(7.6165, 757.96),
        7: CoeficientesANTT(8.0582, 855.55),
        9: CoeficientesANTT(8.8340, 898.87),
    },
    # Tipo 10: Perigosa (conteinerizada)
    10: {
        4: CoeficientesANTT(5.1899, 611.10),
        5: CoeficientesANTT(5.7309, 656.28),
        6: CoeficientesANTT(6.4168, 697.28),
        7: CoeficientesANTT(6.8210, 784.54),
        9: CoeficientesANTT(7.4336, 816.98),
    },
    # Tipo 11: Perigosa (carga geral)
    11: {
        4: CoeficientesANTT(5.1899, 611.10),
        5: CoeficientesANTT(5.7309, 656.28),
        6: CoeficientesANTT(6.4168, 697.28),
        7: CoeficientesANTT(6.8210, 784.54),
        9: CoeficientesANTT(7.4336, 816.98),
    },
    # Tipo 12: Carga Granel Pressurizada
    12: {
        5: CoeficientesANTT(5.3348, 556.92),
        6: CoeficientesANTT(6.0208, 597.91),
        9: CoeficientesANTT(6.9782, 701.32),
    },
}

# =============================================================================
# TABELA C - TRANSPORTE RODOVIÁRIO DE CARGA LOTAÇÃO DE ALTO DESEMPENHO
# =============================================================================
TABELA_C: Dict[int, Dict[int, CoeficientesANTT]] = {
    # Tipo 1: Granel sólido
    1: {
        2: CoeficientesANTT(3.1236, 160.03),
        3: CoeficientesANTT(3.8892, 180.08),
        4: CoeficientesANTT(4.5210, 201.87),
        5: CoeficientesANTT(5.0817, 212.67),
        6: CoeficientesANTT(5.6810, 222.97),
        7: CoeficientesANTT(6.1106, 253.94),
        9: CoeficientesANTT(6.9860, 277.66),
    },
    # Tipo 5: Carga Geral (mais comum)
    5: {
        2: CoeficientesANTT(3.1122, 158.16),
        3: CoeficientesANTT(3.8758, 177.87),
        4: CoeficientesANTT(4.5131, 200.56),
        5: CoeficientesANTT(5.0749, 211.55),
        6: CoeficientesANTT(5.6771, 222.33),
        7: CoeficientesANTT(6.1090, 253.67),
        9: CoeficientesANTT(6.9953, 279.20),
    },
}

# =============================================================================
# MAPEAMENTO DE TIPOS DE CARGA (string -> código)
# =============================================================================
TIPO_CARGA_MAP: Dict[str, int] = {
    # Nomes comuns
    "geral": 5,
    "carga_geral": 5,
    "carga geral": 5,
    "granel_solido": 1,
    "granel solido": 1,
    "granel sólido": 1,
    "granel_liquido": 2,
    "granel liquido": 2,
    "granel líquido": 2,
    "frigorificada": 3,
    "refrigerada": 3,
    "aquecida": 3,
    "conteinerizada": 4,
    "container": 4,
    "neogranel": 6,
    "perigosa": 11,  # Default perigosa = carga geral perigosa
    "perigosa_geral": 11,
    "perigosa_granel_solido": 7,
    "perigosa_granel_liquido": 8,
    "perigosa_frigorificada": 9,
    "perigosa_conteinerizada": 10,
    "pressurizada": 12,
    "granel_pressurizada": 12,
}

# =============================================================================
# MAPEAMENTO DE VEÍCULOS -> EIXOS
# =============================================================================
VEICULO_EIXOS: Dict[str, int] = {
    "vuc": 2,
    "3/4": 2,
    "toco": 2,
    "truck": 3,
    "carreta": 6,  # Carreta padrão = 6 eixos (cavalo 3 + semi 3)
    "carreta_ls": 5,  # Carreta LS = 5 eixos
    "bitrem": 7,
    "rodotrem": 9,
}


class CalculadoraPisoANTT:
    """
    Calculadora de Piso Mínimo ANTT usando tabelas oficiais.
    
    Resolução 6.067 de 17/07/2025
    Fonte: https://anttlegis.antt.gov.br
    
    Vantagens sobre scraping:
    - Sem rate limit
    - Mais rápido
    - Funciona offline
    - Dados sempre atualizados (basta atualizar este arquivo)
    """
    
    def __init__(self):
        self.tabelas = {
            "A": TABELA_A,
            "B": TABELA_B,
            "C": TABELA_C,
        }
    
    def get_tipo_carga_codigo(self, tipo_carga: str) -> int:
        """Converte nome do tipo de carga para código"""
        tipo_lower = tipo_carga.lower().strip()
        return TIPO_CARGA_MAP.get(tipo_lower, 5)  # Default: Carga Geral
    
    def get_eixos_veiculo(self, tipo_veiculo: str) -> int:
        """Retorna número de eixos para o tipo de veículo"""
        tipo_lower = tipo_veiculo.lower().strip()
        return VEICULO_EIXOS.get(tipo_lower, 6)  # Default: Carreta 6 eixos
    
    def get_coeficientes(
        self,
        tipo_carga: int,
        num_eixos: int,
        tipo_operacao: str = "A"
    ) -> Optional[CoeficientesANTT]:
        """
        Busca coeficientes CCD e CC na tabela ANTT.
        
        Args:
            tipo_carga: Código do tipo de carga (1-12)
            num_eixos: Número de eixos (2, 3, 4, 5, 6, 7, 9)
            tipo_operacao: Tipo de tabela (A, B, C, D)
        
        Returns:
            CoeficientesANTT ou None se não encontrado
        """
        tabela = self.tabelas.get(tipo_operacao, TABELA_A)
        
        if tipo_carga not in tabela:
            # Fallback para Carga Geral
            tipo_carga = 5
        
        cargas = tabela.get(tipo_carga, {})
        
        if num_eixos not in cargas:
            # Tenta encontrar o mais próximo
            eixos_disponiveis = sorted(cargas.keys())
            if not eixos_disponiveis:
                return None
            
            # Pega o mais próximo
            num_eixos = min(eixos_disponiveis, key=lambda x: abs(x - num_eixos))
        
        return cargas.get(num_eixos)
    
    def calcular_piso(
        self,
        distancia_km: float,
        num_eixos: int = 6,
        tipo_carga: str = "geral",
        tem_retorno_vazio: bool = True,
        tipo_operacao: str = "A",
        alto_desempenho: bool = False
    ) -> Dict:
        """
        Calcula o piso mínimo ANTT para uma operação.
        
        Args:
            distancia_km: Distância em km
            num_eixos: Número de eixos do veículo
            tipo_carga: Tipo de carga (string ou código)
            tem_retorno_vazio: Se tem retorno vazio
            tipo_operacao: "A" (lotação) ou "B" (veículo automotor)
            alto_desempenho: Se é operação de alto desempenho
        
        Returns:
            Dict com piso_minimo, valor_ida, valor_retorno, coeficientes, etc.
        """
        # Converte tipo de carga se for string
        if isinstance(tipo_carga, str):
            tipo_carga_codigo = self.get_tipo_carga_codigo(tipo_carga)
        else:
            tipo_carga_codigo = tipo_carga
        
        # Seleciona tabela correta
        if alto_desempenho:
            tabela_usar = "C" if tipo_operacao == "A" else "D"
        else:
            tabela_usar = tipo_operacao
        
        # Busca coeficientes
        coef = self.get_coeficientes(tipo_carga_codigo, num_eixos, tabela_usar)
        
        if coef is None:
            # Fallback: usa valores médios
            coef = CoeficientesANTT(
                ccd=6.7301,  # Carga Geral 6 eixos
                cc=660.12
            )
        
        # Calcula valor da ida
        # Fórmula: (CCD × km) + CC
        valor_ida = (coef.ccd * distancia_km) + coef.cc
        
        # Calcula valor do retorno vazio (se aplicável)
        # Retorno vazio = mesma fórmula, sem CC
        valor_retorno_vazio = coef.ccd * distancia_km if tem_retorno_vazio else 0
        
        # Piso mínimo total
        piso_minimo = valor_ida + valor_retorno_vazio
        
        return {
            "success": True,
            "piso_minimo": round(piso_minimo, 2),
            "valor_ida": round(valor_ida, 2),
            "valor_retorno_vazio": round(valor_retorno_vazio, 2),
            "coeficientes": {
                "ccd": coef.ccd,
                "cc": coef.cc,
                "fator_retorno": 1.0 if tem_retorno_vazio else 0.0
            },
            "parametros": {
                "distancia_km": distancia_km,
                "num_eixos": num_eixos,
                "tipo_carga": tipo_carga_codigo,
                "tipo_operacao": tabela_usar,
                "tem_retorno_vazio": tem_retorno_vazio,
                "alto_desempenho": alto_desempenho
            },
            "fonte": "tabela_oficial_antt",
            "resolucao": "6.067/2025",
            "data_vigencia": "18/07/2025"
        }

