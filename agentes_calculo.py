#!/usr/bin/env python3
"""
Sistema de Agentes Especializados em Cálculos
Agentes orquestrados para cálculos determinísticos, heurísticos, algébricos e estatísticos
"""

from typing import Dict, List, Optional, Any, Union
from loguru import logger
import json
import numpy as np
from dataclasses import dataclass

try:
    from scipy import stats
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    logger.warning("SciPy não instalado. Algumas funcionalidades estatísticas podem estar limitadas.")

try:
    from crewai import Agent, Task, Crew, Process
    from crewai.tools import tool
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False
    Agent = None
    Task = None
    Crew = None
    Process = None
    logger.warning("CrewAI não instalado. Instale com: pip install crewai")

from custo_operacional import CustoOperacionalCalculator
from antt_calculator import ANTTCalculator
from config import settings


@dataclass
class CalculoResultado:
    """Resultado de um cálculo"""
    tipo: str  # deterministico, heuristico, algebrico, estatistico
    valor: Union[float, Dict, List]
    metodo: str
    confianca: float  # 0.0 a 1.0
    explicacao: str
    metadados: Dict = None


class AgenteCalculoDeterministico:
    """
    Agente especializado em cálculos determinísticos
    Cálculos exatos baseados em fórmulas matemáticas precisas
    """
    
    def __init__(self):
        self.custo_calc = CustoOperacionalCalculator()
        self.antt_calc = ANTTCalculator()
        logger.info("Agente Cálculo Determinístico inicializado")
    
    def calcular(self, operacao: str, parametros: Dict) -> CalculoResultado:
        """
        Executa cálculo determinístico
        
        Args:
            operacao: Tipo de operação (custo_operacional, piso_antt, distancia, etc)
            parametros: Parâmetros do cálculo
        
        Returns:
            CalculoResultado com valor exato
        """
        try:
            if operacao == "custo_operacional":
                resultado = self.custo_calc.calcular_custo_operacional(**parametros)
                if resultado.get('success'):
                    return CalculoResultado(
                        tipo="deterministico",
                        valor=resultado['custo_total'],
                        metodo="CustoOperacionalCalculator",
                        confianca=1.0,
                        explicacao=f"Cálculo exato baseado em fórmulas: {resultado.get('breakdown', {})}",
                        metadados=resultado
                    )
            
            elif operacao == "piso_antt":
                resultado = self.antt_calc.calculate_piso_antt(**parametros)
                if resultado.get('success'):
                    return CalculoResultado(
                        tipo="deterministico",
                        valor=resultado['piso_minimo'],
                        metodo="ANTTCalculator",
                        confianca=1.0,
                        explicacao=f"Piso ANTT calculado usando fórmula oficial: {resultado.get('fonte', 'formula')}",
                        metadados=resultado
                    )
            
            elif operacao == "distancia":
                # Cálculo determinístico de distância (se fornecida)
                distancia = parametros.get('distancia_km', 0)
                return CalculoResultado(
                    tipo="deterministico",
                    valor=distancia,
                    metodo="ValorFornecido",
                    confianca=1.0,
                    explicacao=f"Distância fornecida: {distancia} km",
                    metadados=parametros
                )
            
            elif operacao == "margem_lucro":
                custo = parametros.get('custo', 0)
                preco = parametros.get('preco', 0)
                if custo > 0:
                    margem = ((preco - custo) / custo) * 100
                    return CalculoResultado(
                        tipo="deterministico",
                        valor=margem,
                        metodo="FormulaMargem",
                        confianca=1.0,
                        explicacao=f"Margem calculada: (({preco} - {custo}) / {custo}) * 100 = {margem:.2f}%",
                        metadados={"custo": custo, "preco": preco, "lucro": preco - custo}
                    )
            
            elif operacao == "preco_sugerido":
                custo = parametros.get('custo', 0)
                margem_desejada = parametros.get('margem_percentual', 15)
                preco = custo * (1 + margem_desejada / 100)
                return CalculoResultado(
                    tipo="deterministico",
                    valor=preco,
                    metodo="FormulaPreco",
                    confianca=1.0,
                    explicacao=f"Preço sugerido: {custo} * (1 + {margem_desejada}/100) = {preco:.2f}",
                    metadados={"custo": custo, "margem": margem_desejada}
                )
            
            elif operacao == "dimensionamento_frota_clusters":
                # Dimensionamento de frota para múltiplos clusters
                from avaliador_veiculo import AvaliadorVeiculo
                avaliador = AvaliadorVeiculo()
                
                # Aceita tanto 'clusters' quanto 'cargas'
                clusters = parametros.get('clusters') or parametros.get('cargas', [])
                tipo_veiculo = parametros.get('tipo_veiculo', 'carreta')
                veiculos_candidatos = parametros.get('veiculos_candidatos', [])
                fator_ocupacao = parametros.get('fator_ocupacao', 0.85)
                foco = parametros.get('foco', 'otimizacao_custo')
                
                if not clusters:
                    raise ValueError("Lista de clusters/cargas vazia")
                
                # Se tem veículos candidatos e foco em otimização volumétrica, escolhe o melhor
                if veiculos_candidatos and foco == 'otimizacao_volumetrica':
                    from custo_operacional import PARAMETROS_VEICULOS
                    melhor_veiculo = max(veiculos_candidatos, 
                                        key=lambda v: PARAMETROS_VEICULOS.get(v.lower(), PARAMETROS_VEICULOS['carreta']).capacidade_m3)
                    tipo_veiculo = melhor_veiculo
                elif veiculos_candidatos and not tipo_veiculo:
                    # Se não especificou tipo_veiculo mas tem candidatos, usa o primeiro
                    tipo_veiculo = veiculos_candidatos[0]
                
                dimensionamento = []
                total_viagens = 0
                total_veiculos = 0
                
                for cluster in clusters:
                    volume_m3 = cluster.get('volume_m3', 0)
                    peso_kg = cluster.get('peso_kg', 0)
                    # Aceita tanto 'nome' quanto 'id'
                    nome_cluster = cluster.get('nome') or cluster.get('id', 'Cluster')
                    
                    if volume_m3 <= 0 and peso_kg <= 0:
                        continue
                    
                    # Calcula viagens necessárias
                    viagens = avaliador.calcular_viagens_necessarias(
                        volume_m3=volume_m3,
                        peso_kg=peso_kg,
                        tipo_veiculo=tipo_veiculo,
                        fator_ocupacao=fator_ocupacao
                    )
                    
                    dimensionamento.append({
                        'cluster': nome_cluster,
                        'volume_m3': volume_m3,
                        'peso_kg': peso_kg,
                        'viagens_necessarias': viagens['viagens_necessarias'],
                        'limitante': viagens['limitante'],
                        'tipo_veiculo': tipo_veiculo
                    })
                    
                    total_viagens += viagens['viagens_necessarias']
                
                # Estima número de veículos (considerando que um veículo pode fazer múltiplas viagens)
                # Assumindo que cada veículo pode fazer 1 viagem por dia útil (22 dias/mês)
                viagens_por_mes = parametros.get('viagens_por_mes_por_veiculo', 22)
                total_veiculos = int((total_viagens / viagens_por_mes) + 0.99) if viagens_por_mes > 0 else total_viagens
                
                return CalculoResultado(
                    tipo="deterministico",
                    valor={
                        'total_viagens': total_viagens,
                        'total_veiculos': total_veiculos,
                        'tipo_veiculo': tipo_veiculo,
                        'dimensionamento_por_cluster': dimensionamento,
                        'viagens_por_mes_por_veiculo': viagens_por_mes
                    },
                    metodo="AvaliadorVeiculo.calcular_viagens_necessarias",
                    confianca=1.0,
                    explicacao=f"Dimensionamento calculado: {total_viagens} viagens necessárias, {total_veiculos} veículos {tipo_veiculo} (considerando {viagens_por_mes} viagens/mês por veículo)",
                    metadados={
                        'clusters_processados': len(dimensionamento),
                        'fator_ocupacao': fator_ocupacao
                    }
                )
            
            else:
                raise ValueError(f"Operação determinística não suportada: {operacao}")
        
        except Exception as e:
            logger.error(f"Erro no cálculo determinístico {operacao}: {e}")
            return CalculoResultado(
                tipo="deterministico",
                valor=0,
                metodo="Erro",
                confianca=0.0,
                explicacao=f"Erro: {str(e)}",
                metadados={"erro": str(e)}
            )


class AgenteCalculoHeuristico:
    """
    Agente especializado em cálculos heurísticos
    Baseado em regras de experiência e aproximações
    """
    
    def __init__(self):
        # Regras heurísticas baseadas em experiência
        self.regras = {
            "custo_medio_km": {
                "vuc": 1.8,
                "toco": 2.2,
                "truck": 2.5,
                "carreta": 2.8,
                "bitrem": 3.2,
                "rodotrem": 3.5
            },
            "tempo_medio_kmh": 60,  # km/h médio em rodovias
            "custo_diaria_motorista": 250,
            "fator_risco": 1.15,  # 15% de margem de segurança
        }
        logger.info("Agente Cálculo Heurístico inicializado")
    
    def calcular(self, operacao: str, parametros: Dict) -> CalculoResultado:
        """
        Executa cálculo heurístico baseado em regras de experiência
        """
        try:
            if operacao == "estimativa_custo_rapida":
                distancia = parametros.get('distancia_km', 0)
                tipo_veiculo = parametros.get('tipo_veiculo', 'carreta')
                custo_km = self.regras["custo_medio_km"].get(tipo_veiculo, 2.8)
                estimativa = distancia * custo_km * self.regras["fator_risco"]
                
                return CalculoResultado(
                    tipo="heuristico",
                    valor=estimativa,
                    metodo="RegraExperiencia",
                    confianca=0.75,  # 75% de confiança (aproximação)
                    explicacao=f"Estimativa rápida: {distancia} km × {custo_km} R$/km × {self.regras['fator_risco']} (fator risco) = {estimativa:.2f}",
                    metadados={"custo_km": custo_km, "fator_risco": self.regras["fator_risco"]}
                )
            
            elif operacao == "tempo_viagem_estimado":
                distancia = parametros.get('distancia_km', 0)
                tempo_horas = distancia / self.regras["tempo_medio_kmh"]
                tempo_dias = tempo_horas / 8  # 8 horas de trabalho por dia
                
                return CalculoResultado(
                    tipo="heuristico",
                    valor=tempo_dias,
                    metodo="RegraTempo",
                    confianca=0.70,
                    explicacao=f"Tempo estimado: {distancia} km ÷ {self.regras['tempo_medio_kmh']} km/h ÷ 8h/dia = {tempo_dias:.2f} dias",
                    metadados={"tempo_horas": tempo_horas, "velocidade_media": self.regras["tempo_medio_kmh"]}
                )
            
            elif operacao == "viabilidade_rapida":
                preco = parametros.get('preco', 0)
                distancia = parametros.get('distancia_km', 0)
                tipo_veiculo = parametros.get('tipo_veiculo', 'carreta')
                
                # Estimativa rápida de custo
                custo_km = self.regras["custo_medio_km"].get(tipo_veiculo, 2.8)
                custo_estimado = distancia * custo_km * self.regras["fator_risco"]
                
                # Decisão heurística
                margem = ((preco - custo_estimado) / custo_estimado) * 100 if custo_estimado > 0 else 0
                
                if margem >= 20:
                    decisao = "ACEITAR"
                    confianca = 0.80
                elif margem >= 10:
                    decisao = "AVALIAR"
                    confianca = 0.70
                else:
                    decisao = "RECUSAR"
                    confianca = 0.75
                
                return CalculoResultado(
                    tipo="heuristico",
                    valor={"decisao": decisao, "margem": margem, "custo_estimado": custo_estimado},
                    metodo="RegraViabilidade",
                    confianca=confianca,
                    explicacao=f"Análise heurística: Margem {margem:.1f}% → {decisao}",
                    metadados={"preco": preco, "custo_estimado": custo_estimado}
                )
            
            elif operacao == "dimensionamento_frota_clusters":
                # Estimativa heurística de dimensionamento de frota
                # Aceita tanto 'clusters' quanto 'cargas'
                clusters = parametros.get('clusters') or parametros.get('cargas', [])
                tipo_veiculo = parametros.get('tipo_veiculo', 'carreta')
                veiculos_candidatos = parametros.get('veiculos_candidatos', [])
                
                if not clusters:
                    raise ValueError("Lista de clusters/cargas vazia")
                
                # Se tem veículos candidatos e foco em otimização, usa o primeiro
                if veiculos_candidatos and parametros.get('foco') == 'otimizacao_volumetrica':
                    # Para otimização volumétrica, escolhe veículo com maior capacidade
                    from custo_operacional import PARAMETROS_VEICULOS
                    melhor_veiculo = max(veiculos_candidatos, 
                                        key=lambda v: PARAMETROS_VEICULOS.get(v.lower(), PARAMETROS_VEICULOS['carreta']).capacidade_m3)
                    tipo_veiculo = melhor_veiculo
                
                total_volume = sum(c.get('volume_m3', 0) for c in clusters)
                total_peso = sum(c.get('peso_kg', 0) for c in clusters)
                
                # Regras heurísticas baseadas no tipo de veículo
                from custo_operacional import PARAMETROS_VEICULOS
                veiculo_params = PARAMETROS_VEICULOS.get(tipo_veiculo.lower(), PARAMETROS_VEICULOS['carreta'])
                capacidade_volume = veiculo_params.capacidade_m3 * 0.85  # 85% de ocupação
                capacidade_peso = veiculo_params.capacidade_kg
                
                # Estimativa heurística: viagens necessárias
                viagens_por_volume = int((total_volume / capacidade_volume) + 0.99) if capacidade_volume > 0 else 0
                viagens_por_peso = int((total_peso / capacidade_peso) + 0.99) if capacidade_peso > 0 else 0
                viagens_necessarias = max(viagens_por_volume, viagens_por_peso, 1)
                
                # Estima veículos (assumindo 22 viagens/mês por veículo)
                viagens_por_mes = parametros.get('viagens_por_mes_por_veiculo', 22)
                veiculos_estimados = int((viagens_necessarias / viagens_por_mes) + 0.99) if viagens_por_mes > 0 else viagens_necessarias
                
                # Aplica fator de risco
                veiculos_com_risco = int(veiculos_estimados * self.regras['fator_risco'])
                
                return CalculoResultado(
                    tipo="heuristico",
                    valor={
                        'veiculos_estimados': veiculos_com_risco,
                        'veiculos_minimos': veiculos_estimados,
                        'viagens_necessarias': viagens_necessarias,
                        'tipo_veiculo': tipo_veiculo,
                        'total_volume_m3': round(total_volume, 2),
                        'total_peso_kg': round(total_peso, 2),
                        'fator_risco_aplicado': self.regras['fator_risco'],
                        'capacidade_volume_m3': round(capacidade_volume, 2),
                        'capacidade_peso_kg': capacidade_peso
                    },
                    metodo="RegrasHeuristicas",
                    confianca=0.7,
                    explicacao=f"Estimativa heurística: {veiculos_com_risco} veículos {tipo_veiculo} para {viagens_necessarias} viagens (mínimo: {veiculos_estimados}, com fator de risco {self.regras['fator_risco']})",
                    metadados={
                        'clusters': len(clusters),
                        'regra_usada': f'Capacidade {tipo_veiculo}: {capacidade_volume:.1f}m³ / {capacidade_peso}kg'
                    }
                )
            
            else:
                raise ValueError(f"Operação heurística não suportada: {operacao}")
        
        except Exception as e:
            logger.error(f"Erro no cálculo heurístico {operacao}: {e}")
            return CalculoResultado(
                tipo="heuristico",
                valor=0,
                metodo="Erro",
                confianca=0.0,
                explicacao=f"Erro: {str(e)}",
                metadados={"erro": str(e)}
            )


class AgenteCalculoAlgebrico:
    """
    Agente especializado em cálculos algébricos
    Manipulação de equações, álgebra, otimização
    """
    
    def __init__(self):
        logger.info("Agente Cálculo Algébrico inicializado")
    
    def calcular(self, operacao: str, parametros: Dict) -> CalculoResultado:
        """
        Executa cálculo algébrico
        """
        try:
            if operacao == "otimizar_preco":
                custo = parametros.get('custo', 0)
                piso_antt = parametros.get('piso_antt', 0)
                margem_minima = parametros.get('margem_minima', 15)
                margem_ideal = parametros.get('margem_ideal', 25)
                
                # Preço mínimo: max(custo * (1 + margem_min), piso_antt)
                preco_min = max(custo * (1 + margem_minima / 100), piso_antt)
                
                # Preço ideal: custo * (1 + margem_ideal)
                preco_ideal = custo * (1 + margem_ideal / 100)
                
                # Preço premium: custo * (1 + margem_ideal * 1.5)
                preco_premium = custo * (1 + margem_ideal * 1.5 / 100)
                
                return CalculoResultado(
                    tipo="algebrico",
                    valor={
                        "preco_minimo": preco_min,
                        "preco_ideal": preco_ideal,
                        "preco_premium": preco_premium
                    },
                    metodo="OtimizacaoAlgebrica",
                    confianca=1.0,
                    explicacao=f"Otimização: min={preco_min:.2f}, ideal={preco_ideal:.2f}, premium={preco_premium:.2f}",
                    metadados={"custo": custo, "piso_antt": piso_antt, "margem_minima": margem_minima, "margem_ideal": margem_ideal}
                )
            
            elif operacao == "equacao_custo_total":
                # Resolve equação: Custo = Combustível + Pedágio + Motorista + Manutenção + Depreciação
                combustivel = parametros.get('combustivel', 0)
                pedagio = parametros.get('pedagio', 0)
                motorista = parametros.get('motorista', 0)
                manutencao = parametros.get('manutencao', 0)
                depreciacao = parametros.get('depreciacao', 0)
                
                custo_total = combustivel + pedagio + motorista + manutencao + depreciacao
                
                return CalculoResultado(
                    tipo="algebrico",
                    valor=custo_total,
                    metodo="SomaAlgebrica",
                    confianca=1.0,
                    explicacao=f"Custo Total = {combustivel} + {pedagio} + {motorista} + {manutencao} + {depreciacao} = {custo_total:.2f}",
                    metadados={
                        "componentes": {
                            "combustivel": combustivel,
                            "pedagio": pedagio,
                            "motorista": motorista,
                            "manutencao": manutencao,
                            "depreciacao": depreciacao
                        }
                    }
                )
            
            elif operacao == "calcular_break_even":
                # Ponto de equilíbrio: onde receita = custo
                custo_fixo = parametros.get('custo_fixo', 0)
                custo_variavel_km = parametros.get('custo_variavel_km', 0)
                preco_km = parametros.get('preco_km', 0)
                
                if preco_km > custo_variavel_km:
                    km_break_even = custo_fixo / (preco_km - custo_variavel_km)
                else:
                    km_break_even = float('inf')
                
                return CalculoResultado(
                    tipo="algebrico",
                    valor=km_break_even,
                    metodo="BreakEven",
                    confianca=1.0,
                    explicacao=f"Break-even: {custo_fixo} / ({preco_km} - {custo_variavel_km}) = {km_break_even:.2f} km",
                    metadados={"custo_fixo": custo_fixo, "custo_variavel_km": custo_variavel_km, "preco_km": preco_km}
                )
            
            elif operacao == "dimensionamento_frota_clusters":
                # Otimização algébrica de dimensionamento de frota
                from avaliador_veiculo import AvaliadorVeiculo
                from custo_operacional import CustoOperacionalCalculator
                avaliador = AvaliadorVeiculo()
                custo_calc = CustoOperacionalCalculator()
                
                # Aceita tanto 'clusters' quanto 'cargas'
                clusters = parametros.get('clusters') or parametros.get('cargas', [])
                tipos_veiculos = parametros.get('tipos_veiculos') or parametros.get('veiculos_candidatos', ['truck', 'carreta'])
                fator_ocupacao = parametros.get('fator_ocupacao', 0.85)
                foco = parametros.get('foco', 'otimizacao_custo')
                
                if not clusters:
                    raise ValueError("Lista de clusters/cargas vazia")
                
                # Calcula distância média estimada (se não fornecida, usa 500km como padrão)
                distancia_media = parametros.get('distancia_media_km', 500)
                
                # Testa diferentes tipos de veículos para otimizar
                melhor_configuracao = None
                melhor_score = float('inf') if foco == 'otimizacao_custo' else 0
                todas_configuracoes = []
                
                for tipo_veiculo in tipos_veiculos:
                    total_viagens = 0
                    dimensionamento_clusters = []
                    
                    for cluster in clusters:
                        volume_m3 = cluster.get('volume_m3', 0)
                        peso_kg = cluster.get('peso_kg', 0)
                        
                        if volume_m3 <= 0 and peso_kg <= 0:
                            continue
                        
                        viagens = avaliador.calcular_viagens_necessarias(
                            volume_m3=volume_m3,
                            peso_kg=peso_kg,
                            tipo_veiculo=tipo_veiculo,
                            fator_ocupacao=fator_ocupacao
                        )
                        total_viagens += viagens['viagens_necessarias']
                        dimensionamento_clusters.append({
                            'cluster': cluster.get('nome') or cluster.get('id', 'Cluster'),
                            'viagens': viagens['viagens_necessarias'],
                            'limitante': viagens['limitante']
                        })
                    
                    # Calcula custo operacional por viagem
                    custo_por_viagem_result = custo_calc.calcular_custo_operacional(
                        distancia_km=distancia_media,
                        tipo_veiculo=tipo_veiculo,
                        tem_retorno_garantido=False
                    )
                    custo_por_viagem = custo_por_viagem_result.get('custo_total', 0) if custo_por_viagem_result.get('success') else 0
                    custo_total = total_viagens * custo_por_viagem
                    
                    # Calcula número de veículos necessários
                    viagens_por_mes = parametros.get('viagens_por_mes_por_veiculo', 22)
                    num_veiculos = int((total_viagens / viagens_por_mes) + 0.99) if viagens_por_mes > 0 else total_viagens
                    
                    # Score baseado no foco
                    if foco == 'otimizacao_custo':
                        score = custo_total  # Menor custo = melhor
                    elif foco == 'otimizacao_volumetrica':
                        # Maior capacidade = melhor (menos viagens)
                        from custo_operacional import PARAMETROS_VEICULOS
                        capacidade = PARAMETROS_VEICULOS.get(tipo_veiculo.lower(), PARAMETROS_VEICULOS['carreta']).capacidade_m3
                        score = -capacidade  # Negativo para maximizar
                    else:
                        score = custo_total
                    
                    config = {
                        'tipo_veiculo': tipo_veiculo,
                        'total_viagens': total_viagens,
                        'num_veiculos': num_veiculos,
                        'custo_total': round(custo_total, 2),
                        'custo_por_viagem': round(custo_por_viagem, 2),
                        'dimensionamento_clusters': dimensionamento_clusters,
                        'score': score
                    }
                    todas_configuracoes.append(config)
                    
                    # Atualiza melhor configuração
                    if foco == 'otimizacao_custo':
                        if score < melhor_score:
                            melhor_score = score
                            melhor_configuracao = config
                    else:
                        if score > melhor_score:
                            melhor_score = score
                            melhor_configuracao = config
                
                return CalculoResultado(
                    tipo="algebrico",
                    valor={
                        'melhor_configuracao': melhor_configuracao,
                        'todas_configuracoes': todas_configuracoes,
                        'foco': foco
                    },
                    metodo="OtimizacaoMultiVeiculo",
                    confianca=0.8,
                    explicacao=f"Otimização algébrica ({foco}): melhor configuração é {melhor_configuracao['tipo_veiculo']} com {melhor_configuracao['total_viagens']} viagens e {melhor_configuracao['num_veiculos']} veículos (custo total: R$ {melhor_configuracao['custo_total']:,.2f})" if melhor_configuracao else "Nenhuma configuração otimizada encontrada",
                    metadados={
                        'tipos_testados': tipos_veiculos,
                        'clusters': len(clusters),
                        'foco_otimizacao': foco
                    }
                )
            
            else:
                raise ValueError(f"Operação algébrica não suportada: {operacao}")
        
        except Exception as e:
            logger.error(f"Erro no cálculo algébrico {operacao}: {e}")
            return CalculoResultado(
                tipo="algebrico",
                valor=0,
                metodo="Erro",
                confianca=0.0,
                explicacao=f"Erro: {str(e)}",
                metadados={"erro": str(e)}
            )


class AgenteCalculoEstatistico:
    """
    Agente especializado em cálculos estatísticos
    Análise estatística, probabilidades, tendências
    """
    
    def __init__(self):
        logger.info("Agente Cálculo Estatístico inicializado")
    
    def calcular(self, operacao: str, parametros: Dict) -> CalculoResultado:
        """
        Executa cálculo estatístico
        """
        try:
            if operacao == "analise_estatistica_custos":
                custos = parametros.get('custos', [])
                if not custos:
                    raise ValueError("Lista de custos vazia")
                
                custos_array = np.array(custos)
                
                media = np.mean(custos_array)
                mediana = np.median(custos_array)
                desvio_padrao = np.std(custos_array)
                variancia = np.var(custos_array)
                minimo = np.min(custos_array)
                maximo = np.max(custos_array)
                q25 = np.percentile(custos_array, 25)
                q75 = np.percentile(custos_array, 75)
                
                return CalculoResultado(
                    tipo="estatistico",
                    valor={
                        "media": float(media),
                        "mediana": float(mediana),
                        "desvio_padrao": float(desvio_padrao),
                        "variancia": float(variancia),
                        "minimo": float(minimo),
                        "maximo": float(maximo),
                        "q25": float(q25),
                        "q75": float(q75),
                        "amostras": len(custos)
                    },
                    metodo="EstatisticaDescritiva",
                    confianca=0.95,
                    explicacao=f"Análise de {len(custos)} amostras: Média={media:.2f}, Mediana={mediana:.2f}, DP={desvio_padrao:.2f}",
                    metadados={"n_amostras": len(custos)}
                )
            
            elif operacao == "previsao_tendencia":
                valores = parametros.get('valores', [])
                if len(valores) < 2:
                    raise ValueError("Necessário pelo menos 2 valores para previsão")
                
                valores_array = np.array(valores)
                indices = np.arange(len(valores))
                
                # Regressão linear simples
                slope, intercept = np.polyfit(indices, valores_array, 1)
                proximo_valor = slope * len(valores) + intercept
                
                # Coeficiente de correlação
                correlacao = np.corrcoef(indices, valores_array)[0, 1]
                
                return CalculoResultado(
                    tipo="estatistico",
                    valor={
                        "proximo_valor": float(proximo_valor),
                        "tendencia": "crescente" if slope > 0 else "decrescente",
                        "inclinacao": float(slope),
                        "correlacao": float(correlacao),
                        "confianca": abs(float(correlacao))
                    },
                    metodo="RegressaoLinear",
                    confianca=abs(float(correlacao)),
                    explicacao=f"Tendência: {slope:.2f} por período, próximo valor estimado: {proximo_valor:.2f}",
                    metadados={"n_pontos": len(valores), "slope": float(slope), "intercept": float(intercept)}
                )
            
            elif operacao == "probabilidade_viabilidade":
                # Análise probabilística baseada em histórico
                historico_margens = parametros.get('historico_margens', [])
                margem_atual = parametros.get('margem_atual', 0)
                
                if not historico_margens:
                    # Se não há histórico, usa distribuição normal assumida
                    probabilidade = 0.5 if margem_atual >= 15 else 0.3
                else:
                    margens_array = np.array(historico_margens)
                    media = np.mean(margens_array)
                    desvio = np.std(margens_array)
                    
                    # Probabilidade de margem_atual ser viável (acima da média)
                    if desvio > 0:
                        if SCIPY_AVAILABLE:
                            z_score = (margem_atual - media) / desvio
                            probabilidade = 1 - stats.norm.cdf(-z_score)
                        else:
                            # Aproximação sem scipy
                            z_score = (margem_atual - media) / desvio
                            # Aproximação simples da distribuição normal
                            probabilidade = 0.5 + 0.5 * np.tanh(z_score)
                    else:
                        probabilidade = 0.5
                
                return CalculoResultado(
                    tipo="estatistico",
                    valor=probabilidade,
                    metodo="ProbabilidadeViabilidade",
                    confianca=0.80,
                    explicacao=f"Probabilidade de viabilidade: {probabilidade*100:.1f}% baseado em análise estatística",
                    metadados={"margem_atual": margem_atual, "n_historico": len(historico_margens)}
                )
            
            elif operacao == "dimensionamento_frota_clusters":
                # Análise estatística de dimensionamento de frota
                # Aceita tanto 'clusters' quanto 'cargas'
                clusters = parametros.get('clusters') or parametros.get('cargas', [])
                
                if not clusters:
                    raise ValueError("Lista de clusters/cargas vazia")
                
                volumes = [c.get('volume_m3', 0) for c in clusters if c.get('volume_m3', 0) > 0]
                pesos = [c.get('peso_kg', 0) for c in clusters if c.get('peso_kg', 0) > 0]
                
                if not volumes and not pesos:
                    raise ValueError("Nenhum dado válido nos clusters")
                
                # Estatísticas descritivas
                stats_result = {
                    'num_clusters': len(clusters),
                    'volume_total': float(sum(volumes)) if volumes else 0.0,
                    'peso_total': float(sum(pesos)) if pesos else 0.0,
                }
                
                if SCIPY_AVAILABLE and volumes:
                    stats_result['volume_medio'] = float(np.mean(volumes))
                    stats_result['volume_std'] = float(np.std(volumes))
                    stats_result['volume_mediano'] = float(np.median(volumes))
                    stats_result['volume_min'] = float(np.min(volumes))
                    stats_result['volume_max'] = float(np.max(volumes))
                
                if SCIPY_AVAILABLE and pesos:
                    stats_result['peso_medio'] = float(np.mean(pesos))
                    stats_result['peso_std'] = float(np.std(pesos))
                    stats_result['peso_mediano'] = float(np.median(pesos))
                    stats_result['peso_min'] = float(np.min(pesos))
                    stats_result['peso_max'] = float(np.max(pesos))
                
                # Estimativa de veículos baseada em distribuição estatística
                # Usa percentil 90 para dimensionar com margem de segurança
                if SCIPY_AVAILABLE and volumes:
                    volume_p90 = float(np.percentile(volumes, 90))
                    # Estima veículos baseado no p90
                    veiculos_p90 = int((volume_p90 / 50) + 0.99)  # 1 veículo para cada 50m³
                    stats_result['veiculos_estimados_p90'] = veiculos_p90
                    stats_result['volume_p90'] = volume_p90
                
                return CalculoResultado(
                    tipo="estatistico",
                    valor=stats_result,
                    metodo="AnaliseEstatistica",
                    confianca=0.75,
                    explicacao=f"Análise estatística de {len(clusters)} clusters: volume total {stats_result.get('volume_total', 0):.2f} m³ (média: {stats_result.get('volume_medio', 0):.2f} m³), peso total {stats_result.get('peso_total', 0):.2f} kg",
                    metadados={
                        'scipy_disponivel': SCIPY_AVAILABLE,
                        'distribuicao': 'normal' if SCIPY_AVAILABLE else 'nao_calculada'
                    }
                )
            
            else:
                raise ValueError(f"Operação estatística não suportada: {operacao}")
        
        except Exception as e:
            logger.error(f"Erro no cálculo estatístico {operacao}: {e}")
            return CalculoResultado(
                tipo="estatistico",
                valor=0,
                metodo="Erro",
                confianca=0.0,
                explicacao=f"Erro: {str(e)}",
                metadados={"erro": str(e)}
            )


class OrquestradorAgentesCalculo:
    """
    Orquestra agentes especializados em diferentes tipos de cálculos
    Decide qual agente usar e combina resultados
    """
    
    def __init__(self):
        self.agente_deterministico = AgenteCalculoDeterministico()
        self.agente_heuristico = AgenteCalculoHeuristico()
        self.agente_algebrico = AgenteCalculoAlgebrico()
        self.agente_estatistico = AgenteCalculoEstatistico()
        logger.info("Orquestrador de Agentes de Cálculo inicializado")
    
    def calcular(
        self,
        operacao: str,
        parametros: Dict,
        tipos_calculo: Optional[List[str]] = None
    ) -> Dict[str, CalculoResultado]:
        """
        Executa cálculo usando múltiplos agentes e combina resultados
        
        Args:
            operacao: Tipo de operação
            parametros: Parâmetros
            tipos_calculo: Lista de tipos a usar (None = todos)
        
        Returns:
            Dict com resultados de cada agente
        """
        if tipos_calculo is None:
            tipos_calculo = ["deterministico", "heuristico", "algebrico", "estatistico"]
        
        resultados = {}
        
        if "deterministico" in tipos_calculo:
            try:
                resultados["deterministico"] = self.agente_deterministico.calcular(operacao, parametros)
            except Exception as e:
                logger.error(f"Erro no agente determinístico: {e}")
        
        if "heuristico" in tipos_calculo:
            try:
                resultados["heuristico"] = self.agente_heuristico.calcular(operacao, parametros)
            except Exception as e:
                logger.error(f"Erro no agente heurístico: {e}")
        
        if "algebrico" in tipos_calculo:
            try:
                resultados["algebrico"] = self.agente_algebrico.calcular(operacao, parametros)
            except Exception as e:
                logger.error(f"Erro no agente algébrico: {e}")
        
        if "estatistico" in tipos_calculo:
            try:
                resultados["estatistico"] = self.agente_estatistico.calcular(operacao, parametros)
            except Exception as e:
                logger.error(f"Erro no agente estatístico: {e}")
        
        return resultados
    
    def calcular_com_consenso(
        self,
        operacao: str,
        parametros: Dict
    ) -> Dict:
        """
        Calcula usando todos os agentes e gera consenso
        """
        resultados = self.calcular(operacao, parametros)
        
        # Extrai valores principais
        valores = {}
        for tipo, resultado in resultados.items():
            if isinstance(resultado.valor, (int, float)):
                valores[tipo] = resultado.valor
            elif isinstance(resultado.valor, dict):
                # Pega primeiro valor numérico do dict
                for v in resultado.valor.values():
                    if isinstance(v, (int, float)):
                        valores[tipo] = v
                        break
        
        # Calcula consenso (média ponderada por confiança)
        if valores:
            soma_ponderada = sum(v * resultados[t].confianca for t, v in valores.items() if t in resultados)
            soma_pesos = sum(resultados[t].confianca for t in valores.keys() if t in resultados)
            consenso = soma_ponderada / soma_pesos if soma_pesos > 0 else 0
        else:
            consenso = None
        
        return {
            "consenso": consenso,
            "resultados": {t: {
                "valor": r.valor,
                "confianca": r.confianca,
                "metodo": r.metodo,
                "explicacao": r.explicacao
            } for t, r in resultados.items()},
            "recomendacao": self._gerar_recomendacao(resultados)
        }
    
    def _gerar_recomendacao(self, resultados: Dict[str, CalculoResultado]) -> str:
        """Gera recomendação baseada nos resultados"""
        if not resultados:
            return "Nenhum resultado disponível"
        
        # Prioriza resultado com maior confiança
        melhor = max(resultados.items(), key=lambda x: x[1].confianca)
        return f"Recomendação: Usar cálculo {melhor[0]} (confiança: {melhor[1].confianca:.0%}) - {melhor[1].explicacao}"

