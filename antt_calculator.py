#!/usr/bin/env python3
"""
Cliente para calculadora ANTT
Calcula custos de transporte rodoviário usando a calculadora oficial da ANTT (scraping)
"""

import requests
from typing import Dict, Optional, List
from loguru import logger
from cachetools import TTLCache
import json

from antt_scraper import ANTTOfficialScraper
from antt_tabelas import CalculadoraPisoANTT


class ANTTCalculator:
    """
    Cliente para calcular custos usando a calculadora oficial da ANTT
    
    Agora usa scraping do site oficial ao invés de fórmula estática
    """
    
    # Tabela ANTT de referência (valores aproximados - usado apenas como fallback)
    ANTT_TABLE = {
        'tipo_veiculo': {
            'truck': {'custo_km': 2.50, 'capacidade_kg': 10000},
            'toco': {'custo_km': 2.20, 'capacidade_kg': 8000},
            'bitruck': {'custo_km': 2.80, 'capacidade_kg': 12000},
            'carreta': {'custo_km': 3.00, 'capacidade_kg': 15000},
            'vuc': {'custo_km': 1.80, 'capacidade_kg': 3000},
            'utilitario': {'custo_km': 1.50, 'capacidade_kg': 1000}
        },
        'tipo_carga': {
            'geral': {'multiplicador': 1.0},
            'fragil': {'multiplicador': 1.2},
            'perigosa': {'multiplicador': 1.5},
            'refrigerada': {'multiplicador': 1.3},
            'granel': {'multiplicador': 0.9}
        }
    }
    
    def __init__(self, api_key: Optional[str] = None, cache_ttl: int = 86400, use_official: bool = True):
        """
        Inicializa o calculador ANTT
        
        Args:
            api_key: Chave de API (não usado, mantido para compatibilidade)
            cache_ttl: TTL do cache em segundos
            use_official: Se True, usa calculadora oficial (scraping). Se False, usa fórmula estática
        """
        self.api_key = api_key
        self.cache = TTLCache(maxsize=500, ttl=cache_ttl)
        self.use_official = use_official
        
        # Inicializa scraper oficial se habilitado
        if self.use_official:
            try:
                self.scraper = ANTTOfficialScraper(cache_ttl=cache_ttl)
                logger.info("ANTT Calculator inicializado com calculadora oficial (scraping)")
            except Exception as e:
                logger.warning(f"Erro ao inicializar scraper oficial, usando fallback: {e}")
                self.use_official = False
                self.scraper = None
        else:
            self.scraper = None
            logger.info("ANTT Calculator inicializado com fórmula estática (fallback)")
        
        # Inicializa calculadora com tabelas oficiais (fallback para rate limit)
        try:
            self.calculadora_tabelas = CalculadoraPisoANTT()
            logger.info("Calculadora de tabelas oficiais ANTT inicializada (fallback)")
        except Exception as e:
            logger.warning(f"Erro ao inicializar calculadora de tabelas: {e}")
            self.calculadora_tabelas = None
    
    def calculate_piso_antt(
        self,
        distancia_km: float,
        numero_eixos: int,
        tem_retorno_vazio: bool = True,
        tipo_carga: str = 'geral'
    ) -> Dict:
        """
        Calcula piso mínimo ANTT usando calculadora oficial (scraping) ou fórmula fallback
        
        Args:
            distancia_km: Distância em quilômetros
            numero_eixos: Número de eixos do veículo
            tem_retorno_vazio: Se há retorno vazio (padrão: True)
            tipo_carga: Tipo de carga (geral, fragil, perigosa, refrigerada, granel, etc.)
        
        Returns:
            Dict com piso ANTT e coeficientes
        """
        # Tenta usar calculadora oficial primeiro
        if self.use_official and self.scraper:
            try:
                resultado_oficial = self.scraper.calcular_piso_oficial(
                    distancia_km=distancia_km,
                    numero_eixos=numero_eixos,
                    tipo_carga=tipo_carga,
                    retorno_vazio=tem_retorno_vazio
                )
                
                # Trata None ou dict com success=False (rate limit ou erro)
                if resultado_oficial is None:
                    logger.warning("Calculadora oficial retornou None (possível rate limit). Usando tabelas oficiais.")
                    # Força uso de tabelas oficiais
                    resultado_oficial = {'success': False, 'rate_limit': True}
                
                # Verifica se é rate limit
                is_rate_limit = (
                    resultado_oficial.get('rate_limit', False) or
                    'rate limit' in str(resultado_oficial.get('error', '')).lower() or
                    'bloqueio' in str(resultado_oficial.get('error', '')).lower() or
                    '429' in str(resultado_oficial.get('error', ''))
                )
                
                if is_rate_limit and self.calculadora_tabelas:
                    logger.info("Rate limit detectado na calculadora oficial. Usando tabelas oficiais ANTT (Resolução 6.067/2025).")
                    # Usa tabelas oficiais como fallback
                    resultado_tabelas = self.calculadora_tabelas.calcular_piso(
                        distancia_km=distancia_km,
                        num_eixos=numero_eixos,
                        tipo_carga=tipo_carga,
                        tem_retorno_vazio=tem_retorno_vazio,
                        tipo_operacao="A"  # Lotação (padrão)
                    )
                    
                    if resultado_tabelas.get('success'):
                        return {
                            'success': True,
                            'distancia_km': round(distancia_km, 2),
                            'numero_eixos': numero_eixos,
                            'tem_retorno_vazio': tem_retorno_vazio,
                            'tipo_carga': tipo_carga,
                            'coeficientes': resultado_tabelas.get('coeficientes', {}),
                            'piso_minimo': resultado_tabelas.get('piso_minimo', 0),
                            'valor_ida': resultado_tabelas.get('valor_ida'),
                            'valor_retorno_vazio': resultado_tabelas.get('valor_retorno_vazio'),
                            'operacao_transporte': f"Tabela {resultado_tabelas.get('parametros', {}).get('tipo_operacao', 'A')}",
                            'fonte': resultado_tabelas.get('fonte', 'tabela_oficial_antt'),
                            'resolucao': resultado_tabelas.get('resolucao', '6.067/2025')
                        }
                
                if resultado_oficial and resultado_oficial.get('success'):
                    # Formata resultado no formato esperado
                    return {
                        'success': True,
                        'distancia_km': round(resultado_oficial.get('distancia_km', distancia_km), 2),
                        'numero_eixos': numero_eixos,
                        'tem_retorno_vazio': tem_retorno_vazio,
                        'tipo_carga': tipo_carga,
                        'coeficientes': {
                            'ccd': resultado_oficial.get('coeficientes', {}).get('ccd'),
                            'cc': resultado_oficial.get('coeficientes', {}).get('cc'),
                            'fator_retorno': 1.3 if tem_retorno_vazio else 1.0
                        },
                        'piso_minimo': round(resultado_oficial.get('piso_minimo', 0), 2),
                        'valor_ida': resultado_oficial.get('valor_ida'),
                        'valor_retorno_vazio': resultado_oficial.get('valor_retorno_vazio'),
                        'operacao_transporte': resultado_oficial.get('operacao_transporte'),
                        'fonte': 'calculadora_oficial'
                    }
                # Se não foi sucesso e não foi rate limit, loga o erro e continua para fallback
                if not is_rate_limit:
                    error_msg = resultado_oficial.get('error', 'Erro desconhecido') if resultado_oficial else 'Resultado None'
                    logger.warning(f"Erro na calculadora oficial: {error_msg}. Usando fallback.")
            except Exception as e:
                logger.warning(f"Erro ao usar calculadora oficial: {e}. Usando fallback.")
        
        # Fallback 1: Tenta usar tabelas oficiais se disponível
        if self.calculadora_tabelas:
            try:
                logger.info("Usando tabelas oficiais ANTT (Resolução 6.067/2025) como fallback")
                resultado_tabelas = self.calculadora_tabelas.calcular_piso(
                    distancia_km=distancia_km,
                    num_eixos=numero_eixos,
                    tipo_carga=tipo_carga,
                    tem_retorno_vazio=tem_retorno_vazio,
                    tipo_operacao="A"  # Lotação (padrão)
                )
                
                if resultado_tabelas.get('success'):
                    return {
                        'success': True,
                        'distancia_km': round(distancia_km, 2),
                        'numero_eixos': numero_eixos,
                        'tem_retorno_vazio': tem_retorno_vazio,
                        'tipo_carga': tipo_carga,
                        'coeficientes': resultado_tabelas.get('coeficientes', {}),
                        'piso_minimo': resultado_tabelas.get('piso_minimo', 0),
                        'valor_ida': resultado_tabelas.get('valor_ida'),
                        'valor_retorno_vazio': resultado_tabelas.get('valor_retorno_vazio'),
                        'operacao_transporte': f"Tabela {resultado_tabelas.get('parametros', {}).get('tipo_operacao', 'A')}",
                        'fonte': resultado_tabelas.get('fonte', 'tabela_oficial_antt'),
                        'resolucao': resultado_tabelas.get('resolucao', '6.067/2025')
                    }
            except Exception as e:
                logger.warning(f"Erro ao usar tabelas oficiais: {e}. Usando fórmula estática.")
        
        # Fallback 2: usa fórmula estática do PRD (último recurso)
        logger.debug("Usando fórmula estática (fallback final)")
        ccd = 2.50 + (numero_eixos * 0.35)  # Coeficiente de Custo de Deslocamento
        cc = 200 + (numero_eixos * 50)      # Custo de Carga/Descarga
        fator_retorno = 1.3 if tem_retorno_vazio else 1.0
        piso_antt = (ccd * distancia_km + cc) * fator_retorno
        
        return {
            'success': True,
            'distancia_km': round(distancia_km, 2),
            'numero_eixos': numero_eixos,
            'tem_retorno_vazio': tem_retorno_vazio,
            'tipo_carga': tipo_carga,
            'coeficientes': {
                'ccd': round(ccd, 2),
                'cc': round(cc, 2),
                'fator_retorno': round(fator_retorno, 2)
            },
            'piso_minimo': round(piso_antt, 2),
            'fonte': 'formula_estatica'
        }
    
    def calculate_cost(
        self,
        distance_km: float,
        tipo_veiculo: str = 'truck',
        tipo_carga: str = 'geral',
        peso_kg: Optional[float] = None,
        volume_m3: Optional[float] = None,
        numero_eixos: Optional[int] = None,
        tem_retorno_vazio: bool = True
    ) -> Dict:
        """
        Calcula custo de transporte usando tabela ANTT
        Agora também calcula piso ANTT usando fórmula do PRD
        
        Args:
            distance_km: Distância em quilômetros
            tipo_veiculo: Tipo do veículo (truck, toco, bitruck, carreta, vuc, utilitario)
            tipo_carga: Tipo de carga (geral, fragil, perigosa, refrigerada, granel)
            peso_kg: Peso em kg (opcional)
            volume_m3: Volume em m³ (opcional)
            numero_eixos: Número de eixos (opcional, tenta inferir do tipo_veiculo)
            tem_retorno_vazio: Se há retorno vazio (padrão: True)
        
        Returns:
            Dict com custos calculados e piso ANTT
        """
        cache_key = f"{distance_km}|{tipo_veiculo}|{tipo_carga}|{peso_kg}|{volume_m3}|{numero_eixos}|{tem_retorno_vazio}"
        
        if cache_key in self.cache:
            logger.debug(f"Cache hit para cálculo ANTT")
            return self.cache[cache_key]
        
        try:
            # Busca configuração do veículo
            veiculo_config = self.ANTT_TABLE['tipo_veiculo'].get(
                tipo_veiculo.lower(),
                self.ANTT_TABLE['tipo_veiculo']['truck']  # default
            )
            
            # Busca configuração da carga
            carga_config = self.ANTT_TABLE['tipo_carga'].get(
                tipo_carga.lower(),
                self.ANTT_TABLE['tipo_carga']['geral']  # default
            )
            
            # Determina número de eixos
            if numero_eixos is None:
                # Mapeamento básico (pode ser melhorado)
                eixos_map = {
                    'vuc': 2, '3/4': 2, 'toco': 2,
                    'truck': 3, 'bitruck': 3,
                    'carreta': 6, 'bitrem': 7, 'rodotrem': 9
                }
                numero_eixos = eixos_map.get(tipo_veiculo.lower(), 3)
            
            # Calcula piso ANTT usando calculadora oficial ou fórmula fallback
            piso_antt_result = self.calculate_piso_antt(
                distancia_km=distance_km,
                numero_eixos=numero_eixos,
                tem_retorno_vazio=tem_retorno_vazio,
                tipo_carga=tipo_carga
            )
            
            # Custo base por km (mantém método antigo para compatibilidade)
            custo_base_km = veiculo_config['custo_km']
            
            # Aplica multiplicador do tipo de carga
            custo_ajustado_km = custo_base_km * carga_config['multiplicador']
            
            # Custo total
            custo_total = distance_km * custo_ajustado_km
            
            # Verifica capacidade
            capacidade_kg = veiculo_config['capacidade_kg']
            sobrecarga = False
            if peso_kg and peso_kg > capacidade_kg:
                sobrecarga = True
                # Multa por sobrecarga (20% adicional)
                custo_total *= 1.2
            
            # Adiciona custos fixos (pedágio, seguro, etc.)
            # Estimativa: 5% do custo total
            custos_fixos = custo_total * 0.05
            custo_final = custo_total + custos_fixos
            
            result = {
                'success': True,
                'distance_km': round(distance_km, 2),
                'tipo_veiculo': tipo_veiculo,
                'tipo_carga': tipo_carga,
                'custo_base_km': round(custo_base_km, 2),
                'custo_ajustado_km': round(custo_ajustado_km, 2),
                'custo_transporte': round(custo_total, 2),
                'custos_fixos': round(custos_fixos, 2),
                'custo_total': round(custo_final, 2),
                'capacidade_kg': capacidade_kg,
                'sobrecarga': sobrecarga,
                'peso_kg': peso_kg,
                'volume_m3': volume_m3,
                # Adiciona piso ANTT
                'piso_antt': piso_antt_result
            }
            
            # Salva no cache
            self.cache[cache_key] = result
            
            logger.info(f"Custo ANTT calculado: R$ {custo_final:.2f} para {distance_km} km")
            
            return result
            
        except Exception as e:
            logger.error(f"Erro ao calcular custo ANTT: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def compare_vehicles(
        self,
        distance_km: float,
        tipo_carga: str = 'geral',
        peso_kg: Optional[float] = None
    ) -> Dict:
        """
        Compara custos entre diferentes tipos de veículos
        
        Returns:
            Dict com comparação de custos por tipo de veículo
        """
        veiculos = self.ANTT_TABLE['tipo_veiculo'].keys()
        
        comparacao = []
        for veiculo in veiculos:
            resultado = self.calculate_cost(
                distance_km=distance_km,
                tipo_veiculo=veiculo,
                tipo_carga=tipo_carga,
                peso_kg=peso_kg
            )
            
            if resultado['success']:
                comparacao.append({
                    'tipo_veiculo': veiculo,
                    'custo_total': resultado['custo_total'],
                    'custo_km': resultado['custo_ajustado_km'],
                    'capacidade_kg': resultado['capacidade_kg'],
                    'viabilidade': 'viável' if not resultado.get('sobrecarga', False) else 'sobrecarga'
                })
        
        # Ordena por custo
        comparacao.sort(key=lambda x: x['custo_total'])
        
        return {
            'success': True,
            'distance_km': distance_km,
            'tipo_carga': tipo_carga,
            'comparacao': comparacao,
            'melhor_opcao': comparacao[0] if comparacao else None
        }
