#!/usr/bin/env python3
"""
Cliente para API FIPE
Consulta valores de veículos (marcas, modelos, anos, preços)
"""

import requests
from typing import Dict, List, Optional
from loguru import logger
from cachetools import TTLCache
import time


class FIPEClient:
    """Cliente para interagir com API FIPE"""
    
    def __init__(self, base_url: str = "https://parallelum.com.br/fipe/api/v1", cache_ttl: int = 86400):
        self.base_url = base_url.rstrip('/')
        self.cache = TTLCache(maxsize=1000, ttl=cache_ttl)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        logger.info("FIPE Client inicializado")
    
    def _cache_key(self, *args) -> str:
        """Gera chave de cache"""
        return "|".join(str(arg) for arg in args)
    
    def get_vehicle_types(self) -> List[Dict]:
        """Retorna tipos de veículos disponíveis"""
        cache_key = self._cache_key("types")
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            response = self.session.get(f"{self.base_url}/carros/marcas", timeout=10)
            response.raise_for_status()
            
            # A API FIPE tem carros, motos e caminhões
            types = [
                {'codigo': 'carros', 'nome': 'Carros'},
                {'codigo': 'motos', 'nome': 'Motos'},
                {'codigo': 'caminhoes', 'nome': 'Caminhões'}
            ]
            
            self.cache[cache_key] = types
            return types
            
        except Exception as e:
            logger.error(f"Erro ao buscar tipos de veículos: {e}")
            return []
    
    def get_brands(self, vehicle_type: str = 'carros') -> List[Dict]:
        """
        Retorna marcas disponíveis para um tipo de veículo
        
        Args:
            vehicle_type: Tipo de veículo (carros, motos, caminhoes)
        """
        cache_key = self._cache_key("brands", vehicle_type)
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            response = self.session.get(
                f"{self.base_url}/{vehicle_type}/marcas",
                timeout=10
            )
            response.raise_for_status()
            brands = response.json()
            
            self.cache[cache_key] = brands
            logger.info(f"Encontradas {len(brands)} marcas para {vehicle_type}")
            return brands
            
        except Exception as e:
            logger.error(f"Erro ao buscar marcas: {e}")
            return []
    
    def get_models(self, vehicle_type: str, brand_code: str) -> List[Dict]:
        """
        Retorna modelos de uma marca
        
        Args:
            vehicle_type: Tipo de veículo
            brand_code: Código da marca
        """
        cache_key = self._cache_key("models", vehicle_type, brand_code)
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            response = self.session.get(
                f"{self.base_url}/{vehicle_type}/marcas/{brand_code}/modelos",
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            models = data.get('modelos', [])
            
            self.cache[cache_key] = models
            logger.info(f"Encontrados {len(models)} modelos para marca {brand_code}")
            return models
            
        except Exception as e:
            logger.error(f"Erro ao buscar modelos: {e}")
            return []
    
    def get_years(self, vehicle_type: str, brand_code: str, model_code: str) -> List[Dict]:
        """
        Retorna anos disponíveis para um modelo
        
        Args:
            vehicle_type: Tipo de veículo
            brand_code: Código da marca
            model_code: Código do modelo
        """
        cache_key = self._cache_key("years", vehicle_type, brand_code, model_code)
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            response = self.session.get(
                f"{self.base_url}/{vehicle_type}/marcas/{brand_code}/modelos/{model_code}/anos",
                timeout=10
            )
            response.raise_for_status()
            years = response.json()
            
            self.cache[cache_key] = years
            return years
            
        except Exception as e:
            logger.error(f"Erro ao buscar anos: {e}")
            return []
    
    def get_price(
        self,
        vehicle_type: str,
        brand_code: str,
        model_code: str,
        year_code: str
    ) -> Dict:
        """
        Retorna preço FIPE de um veículo específico
        
        Args:
            vehicle_type: Tipo de veículo
            brand_code: Código da marca
            model_code: Código do modelo
            year_code: Código do ano
        
        Returns:
            Dict com informações do veículo e preço FIPE
        """
        cache_key = self._cache_key("price", vehicle_type, brand_code, model_code, year_code)
        
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            response = self.session.get(
                f"{self.base_url}/{vehicle_type}/marcas/{brand_code}/modelos/{model_code}/anos/{year_code}",
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            # Extrai preço (vem como string "R$ 50.000,00")
            preco_str = data.get('Valor', 'R$ 0,00')
            preco_num = self._parse_price(preco_str)
            
            result = {
                'success': True,
                'tipo_veiculo': vehicle_type,
                'marca': data.get('Marca', ''),
                'modelo': data.get('Modelo', ''),
                'ano': data.get('AnoModelo', ''),
                'combustivel': data.get('Combustivel', ''),
                'codigo_fipe': data.get('CodigoFipe', ''),
                'mes_referencia': data.get('MesReferencia', ''),
                'valor': preco_str,
                'valor_numerico': preco_num,
                'data_consulta': data.get('DataConsulta', '')
            }
            
            self.cache[cache_key] = result
            logger.info(f"Preço FIPE consultado: {data.get('Marca')} {data.get('Modelo')} = {preco_str}")
            
            return result
            
        except Exception as e:
            logger.error(f"Erro ao buscar preço FIPE: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def search_vehicle(
        self,
        marca: str,
        modelo: str,
        ano: Optional[int] = None,
        vehicle_type: str = 'carros'
    ) -> Dict:
        """
        Busca veículo por nome (busca aproximada)
        
        Args:
            marca: Nome da marca
            modelo: Nome do modelo
            ano: Ano do veículo (opcional)
            vehicle_type: Tipo de veículo
        """
        try:
            # Busca marcas
            brands = self.get_brands(vehicle_type)
            brand_match = None
            
            for brand in brands:
                if marca.lower() in brand['nome'].lower() or brand['nome'].lower() in marca.lower():
                    brand_match = brand
                    break
            
            if not brand_match:
                return {
                    'success': False,
                    'error': f'Marca "{marca}" não encontrada'
                }
            
            # Busca modelos
            models = self.get_models(vehicle_type, brand_match['codigo'])
            model_match = None
            
            for model in models:
                if modelo.lower() in model['nome'].lower() or model['nome'].lower() in modelo.lower():
                    model_match = model
                    break
            
            if not model_match:
                return {
                    'success': False,
                    'error': f'Modelo "{modelo}" não encontrado para marca "{marca}"'
                }
            
            # Busca anos
            years = self.get_years(vehicle_type, brand_match['codigo'], model_match['codigo'])
            
            if not years:
                return {
                    'success': False,
                    'error': 'Nenhum ano disponível para este modelo'
                }
            
            # Se ano especificado, busca o mais próximo
            year_match = years[0]  # default: primeiro ano
            if ano:
                for year in years:
                    year_num = int(year['codigo'].split('-')[0])
                    if year_num == ano:
                        year_match = year
                        break
            
            # Busca preço
            price_data = self.get_price(
                vehicle_type,
                brand_match['codigo'],
                model_match['codigo'],
                year_match['codigo']
            )
            
            return {
                'success': True,
                'marca': brand_match['nome'],
                'modelo': model_match['nome'],
                'ano': year_match['nome'],
                'preco_fipe': price_data
            }
            
        except Exception as e:
            logger.error(f"Erro ao buscar veículo: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _parse_price(self, price_str: str) -> float:
        """Converte string de preço para float"""
        try:
            # Remove "R$", espaços e pontos (milhares)
            price_clean = price_str.replace('R$', '').replace(' ', '').replace('.', '').replace(',', '.')
            return float(price_clean)
        except:
            return 0.0
