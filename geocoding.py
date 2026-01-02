#!/usr/bin/env python3
"""
Módulo de Geocodificação e Cálculo de Distâncias
Usa Google Maps Geocoding API + Fórmula de Haversine
"""

import math
from typing import Dict, Optional, Tuple, List
from loguru import logger
from cachetools import TTLCache
import googlemaps


class GeocodingService:
    """Serviço de geocodificação usando Google Maps API"""
    
    def __init__(self, api_key: str, cache_ttl: int = 86400):  # Cache de 24h
        """
        Inicializa serviço de geocodificação
        
        Args:
            api_key: Chave da API do Google Maps
            cache_ttl: TTL do cache em segundos (padrão: 24h)
        """
        if not api_key:
            raise ValueError("API key do Google Maps é obrigatória")
        
        self.client = googlemaps.Client(key=api_key)
        self.cache = TTLCache(maxsize=5000, ttl=cache_ttl)
        logger.info("Geocoding Service inicializado")
    
    def geocode(self, address: str) -> Optional[Dict[str, float]]:
        """
        Geocodifica um endereço para coordenadas (lat, lng)
        
        Args:
            address: Endereço ou local (ex: "Barueri SP", "Limeira SP")
        
        Returns:
            Dict com 'lat' e 'lng' ou None se erro
        """
        # Verifica cache
        cache_key = f"geocode:{address.lower().strip()}"
        if cache_key in self.cache:
            logger.debug(f"Cache hit para geocodificação: {address}")
            return self.cache[cache_key]
        
        try:
            result = self.client.geocode(address)
            
            if not result:
                logger.warning(f"Endereço não encontrado: {address}")
                return None
            
            location = result[0]['geometry']['location']
            coords = {
                'lat': location['lat'],
                'lng': location['lng']
            }
            
            # Salva no cache
            self.cache[cache_key] = coords
            
            logger.debug(f"Geocodificado: {address} -> ({coords['lat']}, {coords['lng']})")
            return coords
            
        except Exception as e:
            logger.error(f"Erro ao geocodificar {address}: {e}")
            return None
    
    def geocode_batch(self, addresses: List[str]) -> Dict[str, Optional[Dict[str, float]]]:
        """
        Geocodifica múltiplos endereços
        
        Args:
            addresses: Lista de endereços
        
        Returns:
            Dict mapeando endereço -> coordenadas
        """
        results = {}
        for address in addresses:
            results[address] = self.geocode(address)
        return results


class HaversineCalculator:
    """Calculadora de distâncias usando fórmula de Haversine"""
    
    # Raio da Terra em km
    EARTH_RADIUS_KM = 6371.0
    
    # Fator de acréscimo para simular trajeto terrestre (20%)
    TERRAIN_FACTOR = 1.20
    
    @staticmethod
    def calculate_distance(
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float,
        apply_terrain_factor: bool = True
    ) -> float:
        """
        Calcula distância entre duas coordenadas usando Haversine
        
        Args:
            lat1, lng1: Coordenadas do ponto 1
            lat2, lng2: Coordenadas do ponto 2
            apply_terrain_factor: Se deve aplicar fator de 20% para trajeto terrestre
        
        Returns:
            Distância em km
        """
        # Converte para radianos
        lat1_rad = math.radians(lat1)
        lng1_rad = math.radians(lng1)
        lat2_rad = math.radians(lat2)
        lng2_rad = math.radians(lng2)
        
        # Diferenças
        dlat = lat2_rad - lat1_rad
        dlng = lng2_rad - lng1_rad
        
        # Fórmula de Haversine
        a = math.sin(dlat / 2) ** 2 + \
            math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlng / 2) ** 2
        c = 2 * math.asin(math.sqrt(a))
        
        # Distância em linha reta
        distance_km = HaversineCalculator.EARTH_RADIUS_KM * c
        
        # Aplica fator de 20% para simular trajeto terrestre
        if apply_terrain_factor:
            distance_km *= HaversineCalculator.TERRAIN_FACTOR
        
        return round(distance_km, 2)
    
    @staticmethod
    def calculate_distance_matrix(
        coordinates: Dict[str, Dict[str, float]]
    ) -> Dict[str, Dict[str, float]]:
        """
        Calcula matriz de distâncias entre múltiplas coordenadas
        
        Args:
            coordinates: Dict mapeando local -> {'lat': float, 'lng': float}
        
        Returns:
            Dict aninhado: {local1: {local2: distancia_km, ...}, ...}
        """
        matrix = {}
        locations = list(coordinates.keys())
        
        for loc1 in locations:
            matrix[loc1] = {}
            coords1 = coordinates[loc1]
            
            if not coords1:
                # Se não conseguiu geocodificar, preenche com inf
                for loc2 in locations:
                    matrix[loc1][loc2] = float('inf')
                continue
            
            for loc2 in locations:
                if loc1 == loc2:
                    matrix[loc1][loc2] = 0.0
                else:
                    coords2 = coordinates[loc2]
                    if not coords2:
                        matrix[loc1][loc2] = float('inf')
                    else:
                        distance = HaversineCalculator.calculate_distance(
                            coords1['lat'], coords1['lng'],
                            coords2['lat'], coords2['lng']
                        )
                        matrix[loc1][loc2] = distance
        
        return matrix
    
    @staticmethod
    def estimate_duration_minutes(distance_km: float, avg_speed_kmh: float = 60.0) -> int:
        """
        Estima duração em minutos baseado na distância
        
        Args:
            distance_km: Distância em km
            avg_speed_kmh: Velocidade média em km/h (padrão: 60 km/h)
        
        Returns:
            Duração estimada em minutos
        """
        if distance_km == 0 or distance_km == float('inf'):
            return 0
        
        duration_hours = distance_km / avg_speed_kmh
        duration_minutes = int(duration_hours * 60)
        
        return duration_minutes

