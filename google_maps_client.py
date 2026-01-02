#!/usr/bin/env python3
"""
Cliente para Google Maps API
Calcula distâncias, rotas e tempos de viagem
"""

import googlemaps
from typing import Dict, List, Optional, Tuple
from loguru import logger
from cachetools import TTLCache
import time


class GoogleMapsClient:
    """Cliente para interagir com Google Maps API"""
    
    def __init__(self, api_key: str, cache_ttl: int = 3600):
        if not api_key:
            raise ValueError("API key do Google Maps é obrigatória")
        
        self.client = googlemaps.Client(key=api_key)
        # Cache para evitar requisições repetidas
        self.cache = TTLCache(maxsize=1000, ttl=cache_ttl)
        logger.info("Google Maps Client inicializado")
    
    def _cache_key(self, origin: str, destination: str, mode: str = "driving") -> str:
        """Gera chave de cache"""
        return f"{origin}|{destination}|{mode}"
    
    def calculate_distance(
        self, 
        origin: str, 
        destination: str, 
        mode: str = "driving",
        avoid: Optional[List[str]] = None
    ) -> Dict:
        """
        Calcula distância e tempo entre origem e destino
        
        Args:
            origin: Endereço ou coordenadas de origem
            destination: Endereço ou coordenadas de destino
            mode: Modo de transporte (driving, walking, bicycling, transit)
            avoid: Lista de coisas a evitar (tolls, highways, ferries, indoor)
        
        Returns:
            Dict com distância (km), duração (minutos), rota, etc.
        """
        cache_key = self._cache_key(origin, destination, mode)
        
        # Verifica cache
        if cache_key in self.cache:
            logger.debug(f"Cache hit para {origin} -> {destination}")
            return self.cache[cache_key]
        
        try:
            # Calcula rota
            result = self.client.directions(
                origin=origin,
                destination=destination,
                mode=mode,
                avoid=avoid or [],
                alternatives=False,
                language='pt-BR'
            )
            
            if not result:
                logger.warning(f"Nenhuma rota encontrada de {origin} para {destination}")
                return {
                    'success': False,
                    'error': 'Nenhuma rota encontrada'
                }
            
            route = result[0]
            leg = route['legs'][0]
            
            # Extrai informações
            distance_km = leg['distance']['value'] / 1000  # metros para km
            duration_min = leg['duration']['value'] / 60  # segundos para minutos
            
            # Coordenadas da rota
            steps = leg['steps']
            route_coords = []
            for step in steps:
                route_coords.append({
                    'lat': step['start_location']['lat'],
                    'lng': step['start_location']['lng']
                })
            
            result_data = {
                'success': True,
                'origin': origin,
                'destination': destination,
                'distance_km': round(distance_km, 2),
                'duration_minutes': round(duration_min, 2),
                'duration_text': leg['duration']['text'],
                'distance_text': leg['distance']['text'],
                'route_coordinates': route_coords,
                'start_address': leg['start_address'],
                'end_address': leg['end_address']
            }
            
            # Salva no cache
            self.cache[cache_key] = result_data
            
            logger.info(f"Distância calculada: {origin} -> {destination} = {distance_km:.2f} km")
            
            return result_data
            
        except Exception as e:
            logger.error(f"Erro ao calcular distância: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def calculate_distance_matrix(
        self,
        origins: List[str],
        destinations: List[str],
        mode: str = "driving"
    ) -> Dict:
        """
        Calcula matriz de distâncias entre múltiplas origens e destinos
        
        Args:
            origins: Lista de endereços de origem
            destinations: Lista de endereços de destino
            mode: Modo de transporte
        
        Returns:
            Matriz de distâncias e durações
        """
        try:
            result = self.client.distance_matrix(
                origins=origins,
                destinations=destinations,
                mode=mode,
                language='pt-BR',
                units='metric'
            )
            
            matrix = []
            for i, origin in enumerate(origins):
                row = []
                for j, destination in enumerate(destinations):
                    element = result['rows'][i]['elements'][j]
                    if element['status'] == 'OK':
                        row.append({
                            'distance_km': element['distance']['value'] / 1000,
                            'duration_minutes': element['duration']['value'] / 60,
                            'distance_text': element['distance']['text'],
                            'duration_text': element['duration']['text']
                        })
                    else:
                        row.append({
                            'error': element['status']
                        })
                matrix.append(row)
            
            return {
                'success': True,
                'matrix': matrix,
                'origins': origins,
                'destinations': destinations
            }
            
        except Exception as e:
            logger.error(f"Erro ao calcular matriz de distâncias: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def calculate_route_with_waypoints(
        self,
        origin: str,
        destination: str,
        waypoints: List[str],
        optimize_waypoints: bool = True,
        mode: str = "driving"
    ) -> Dict:
        """
        Calcula rota com múltiplos waypoints usando Google Directions API
        
        Args:
            origin: Endereço de origem
            destination: Endereço de destino (pode ser a base de retorno)
            waypoints: Lista de endereços intermediários
            optimize_waypoints: Se deve otimizar ordem dos waypoints (Google otimiza)
            mode: Modo de transporte (driving, walking, bicycling, transit)
        
        Returns:
            Dict com distância total, tempo total, sequência otimizada, etc.
        """
        if not waypoints:
            # Se não há waypoints, usa método simples
            return self.calculate_distance(origin, destination, mode)
        
        cache_key = f"route|{origin}|{destination}|{','.join(sorted(waypoints))}|{mode}|{optimize_waypoints}"
        
        # Verifica cache
        if cache_key in self.cache:
            logger.debug(f"Cache hit para rota com {len(waypoints)} waypoints")
            return self.cache[cache_key]
        
        try:
            # Calcula rota com waypoints
            result = self.client.directions(
                origin=origin,
                destination=destination,
                waypoints=waypoints,
                optimize_waypoints=optimize_waypoints,
                mode=mode,
                language='pt-BR'
            )
            
            if not result:
                logger.warning(f"Nenhuma rota encontrada de {origin} para {destination} com {len(waypoints)} waypoints")
                return {
                    'success': False,
                    'error': 'Nenhuma rota encontrada'
                }
            
            route = result[0]
            
            # Calcula distância e tempo totais
            distancia_total_km = 0
            tempo_total_min = 0
            sequencia_otimizada = []
            
            # Ordem otimizada dos waypoints (se optimize_waypoints=True)
            waypoint_order = route.get('waypoint_order', list(range(len(waypoints))))
            
            # Processa cada leg da rota
            for i, leg in enumerate(route['legs']):
                distancia_total_km += leg['distance']['value'] / 1000  # metros para km
                tempo_total_min += leg['duration']['value'] / 60  # segundos para minutos
                
                # Adiciona informações do segmento
                sequencia_otimizada.append({
                    'origem': leg['start_address'],
                    'destino': leg['end_address'],
                    'distancia_km': round(leg['distance']['value'] / 1000, 2),
                    'tempo_min': round(leg['duration']['value'] / 60, 2),
                    'distancia_text': leg['distance']['text'],
                    'tempo_text': leg['duration']['text']
                })
            
            result_data = {
                'success': True,
                'origin': origin,
                'destination': destination,
                'waypoints': waypoints,
                'waypoint_order': waypoint_order,  # Ordem otimizada pelo Google
                'distancia_total_km': round(distancia_total_km, 2),
                'tempo_total_min': round(tempo_total_min, 2),
                'sequencia_otimizada': sequencia_otimizada,
                'num_waypoints': len(waypoints),
                'optimized': optimize_waypoints
            }
            
            # Salva no cache
            self.cache[cache_key] = result_data
            
            logger.info(f"Rota calculada: {origin} -> {destination} com {len(waypoints)} waypoints = {distancia_total_km:.2f} km")
            
            return result_data
            
        except Exception as e:
            logger.error(f"Erro ao calcular rota com waypoints: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def geocode(self, address: str) -> Dict:
        """
        Converte endereço em coordenadas
        
        Args:
            address: Endereço a geocodificar
        
        Returns:
            Dict com coordenadas e informações do endereço
        """
        try:
            result = self.client.geocode(address, language='pt-BR')
            
            if not result:
                return {
                    'success': False,
                    'error': 'Endereço não encontrado'
                }
            
            location = result[0]['geometry']['location']
            
            return {
                'success': True,
                'address': address,
                'formatted_address': result[0]['formatted_address'],
                'lat': location['lat'],
                'lng': location['lng'],
                'place_id': result[0].get('place_id')
            }
            
        except Exception as e:
            logger.error(f"Erro ao geocodificar endereço: {e}")
            return {
                'success': False,
                'error': str(e)
            }
