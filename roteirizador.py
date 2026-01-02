#!/usr/bin/env python3
"""
Módulo de Roteirização com OR-Tools
====================================
Substitui Nearest Neighbor + 2-opt por algoritmo profissional do Google OR-Tools.

Recursos:
- VRP (Vehicle Routing Problem) com múltiplos veículos
- Clustering automático por proximidade
- Limite de paradas por veículo
- Matriz Haversine com fator 1.2
- Retorna rotas prontas para validação no Google Maps (≤25 waypoints cada)

Changelog:
- v1.0.0: Implementação inicial com OR-Tools CVRP
"""

from typing import Dict, List, Optional, Tuple
from loguru import logger
from datetime import datetime, timedelta
import urllib.parse
import math

from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

from geocoding import GeocodingService


class HaversineCalculator:
    """Calcula distâncias usando fórmula de Haversine"""
    
    EARTH_RADIUS_KM = 6371.0
    TERRAIN_FACTOR = 1.2  # 20% adicional para terreno/estradas reais
    
    @staticmethod
    def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calcula distância entre dois pontos em km usando Haversine.
        Aplica fator 1.2 para aproximar distância real de estrada.
        """
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (math.sin(delta_lat / 2) ** 2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distancia = HaversineCalculator.EARTH_RADIUS_KM * c
        return distancia * HaversineCalculator.TERRAIN_FACTOR


class RoteirizadorORTools:
    """
    Roteirizador usando Google OR-Tools.
    
    Resolve VRP (Vehicle Routing Problem) com:
    - Múltiplos veículos
    - Limite de paradas por veículo
    - Otimização de distância total
    - Clustering automático por proximidade geográfica
    """
    
    def __init__(self, geocoding_service: Optional[GeocodingService] = None, api_key: Optional[str] = None):
        """
        Inicializa o roteirizador OR-Tools.
        
        Args:
            geocoding_service: Serviço de geocodificação
            api_key: Chave da API do Google Maps (para criar geocoding_service se não fornecido)
        """
        if geocoding_service:
            self.geocoding = geocoding_service
        elif api_key:
            self.geocoding = GeocodingService(api_key=api_key)
        else:
            self.geocoding = None
        
        logger.info("RoteirizadorORTools inicializado")
    
    def roteirizar_multiplos_veiculos(
        self,
        paradas: List[Dict],
        base: str,
        num_veiculos: Optional[int] = None,
        max_paradas_por_veiculo: int = 20,
        retornar_base: bool = True,
        hora_saida: str = "08:00"
    ) -> Dict:
        """
        Roteiriza paradas dividindo automaticamente em múltiplos veículos/rotas.
        
        Args:
            paradas: Lista de paradas [{"local": "Cidade UF", "tipo": "entrega"}, ...]
            base: Base de saída/retorno
            num_veiculos: Número de veículos (None = calcula automaticamente)
            max_paradas_por_veiculo: Máximo de paradas por veículo (default: 20 para caber no Google Maps)
            retornar_base: Se deve retornar à base ao final
            hora_saida: Hora de saída (HH:MM)
        
        Returns:
            Dict com rotas otimizadas por veículo
        """
        if not paradas:
            return {'success': False, 'error': 'Lista de paradas vazia'}
        
        if not self.geocoding:
            return {'success': False, 'error': 'Serviço de geocodificação não disponível'}
        
        try:
            # 1. GEOCODIFICAÇÃO (com logs detalhados)
            total_paradas = len(paradas)
            logger.info(f"🔍 Geocodificando {total_paradas} paradas + base...")
            
            locais = [base] + [p['local'] for p in paradas]
            coordenadas = {}
            paradas_sem_geocod = []
            
            for idx, local in enumerate(locais, 1):
                coords = self.geocoding.geocode(local)
                if not coords:
                    logger.warning(f"  [{idx}/{len(locais)}] ❌ Falha: {local}")
                    # Tenta só cidade/UF
                    partes = local.split(',')
                    if len(partes) >= 2:
                        cidade_uf = f"{partes[-2].strip()}, {partes[-1].strip()}"
                        coords = self.geocoding.geocode(cidade_uf)
                        if coords:
                            logger.info(f"  [{idx}/{len(locais)}] ✅ Fallback (cidade/UF): {cidade_uf}")
                        else:
                            if local != base:  # Não adiciona base na lista de falhas
                                paradas_sem_geocod.append(local)
                    else:
                        if local != base:
                            paradas_sem_geocod.append(local)
                else:
                    if idx % 10 == 0 or local == base:  # Log a cada 10 ou se for base
                        logger.debug(f"  [{idx}/{len(locais)}] ✅ {local}")
                
                if coords:
                    coordenadas[local] = coords
            
            # Log resumo
            total_geocod = len(coordenadas) - 1  # -1 porque base sempre é geocodificada
            logger.info(f"📊 Geocodificação: {total_geocod}/{total_paradas} paradas geocodificadas")
            if paradas_sem_geocod:
                logger.warning(f"⚠️ {len(paradas_sem_geocod)} endereços não geocodificados:")
                for local in paradas_sem_geocod[:10]:  # Mostra primeiros 10
                    logger.warning(f"   - {local}")
                if len(paradas_sem_geocod) > 10:
                    logger.warning(f"   ... e mais {len(paradas_sem_geocod) - 10} endereços")
            
            # Filtra paradas que não foram geocodificadas
            paradas_validas = []
            locais_validos = [base]
            for p in paradas:
                if p['local'] in coordenadas:
                    paradas_validas.append(p)
                    locais_validos.append(p['local'])
                else:
                    logger.warning(f"Parada ignorada (não geocodificada): {p['local']}")
            
            if not paradas_validas:
                return {'success': False, 'error': f'Nenhuma parada pôde ser geocodificada. Total: {total_paradas}, Falhas: {len(paradas_sem_geocod)}'}
            
            logger.info(f"✅ Geocodificação: {len(paradas_validas)}/{len(paradas)} paradas válidas")
            
            # 2. MATRIZ DE DISTÂNCIAS HAVERSINE
            logger.info("Calculando matriz de distâncias (Haversine × 1.2)...")
            n = len(locais_validos)
            matriz_distancias = [[0] * n for _ in range(n)]
            
            for i, local_i in enumerate(locais_validos):
                for j, local_j in enumerate(locais_validos):
                    if i != j:
                        coord_i = coordenadas[local_i]
                        coord_j = coordenadas[local_j]
                        # Geocoding retorna dict com 'lat' e 'lng' - garante que são float
                        lat1 = float(coord_i.get('lat', 0))
                        lon1 = float(coord_i.get('lng', 0))
                        lat2 = float(coord_j.get('lat', 0))
                        lon2 = float(coord_j.get('lng', 0))
                        
                        # Validação: garante que são números válidos
                        if not all(isinstance(x, (int, float)) and not math.isnan(x) for x in [lat1, lon1, lat2, lon2]):
                            logger.warning(f"Coordenadas inválidas: {local_i} -> ({lat1}, {lon1}), {local_j} -> ({lat2}, {lon2})")
                            matriz_distancias[i][j] = 0
                            continue
                        
                        dist = HaversineCalculator.haversine(lat1, lon1, lat2, lon2)
                        # Converte para metros (OR-Tools trabalha melhor com inteiros)
                        # Garante que é int, não string
                        matriz_distancias[i][j] = int(round(dist * 1000))
            
            # 3. CALCULA NÚMERO DE VEÍCULOS
            if num_veiculos is None:
                num_veiculos = max(1, math.ceil(len(paradas_validas) / max_paradas_por_veiculo))
            
            logger.info(f"Usando {num_veiculos} veículo(s) para {len(paradas_validas)} paradas")
            
            # 4. CONFIGURA OR-TOOLS
            logger.info("Configurando OR-Tools VRP...")
            
            # Cria o gerenciador de dados
            manager = pywrapcp.RoutingIndexManager(
                n,  # Número de nós (base + paradas)
                num_veiculos,  # Número de veículos
                0   # Índice do depósito (base)
            )
            
            # Cria o modelo de roteamento
            routing = pywrapcp.RoutingModel(manager)
            
            # Callback de distância
            def distance_callback(from_index, to_index):
                from_node = manager.IndexToNode(from_index)
                to_node = manager.IndexToNode(to_index)
                return matriz_distancias[from_node][to_node]
            
            transit_callback_index = routing.RegisterTransitCallback(distance_callback)
            routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
            
            # Adiciona restrição de capacidade (número de paradas)
            def demand_callback(from_index):
                from_node = manager.IndexToNode(from_index)
                # Depósito tem demanda 0, paradas têm demanda 1
                return 0 if from_node == 0 else 1
            
            demand_callback_index = routing.RegisterUnaryTransitCallback(demand_callback)
            
            routing.AddDimensionWithVehicleCapacity(
                demand_callback_index,
                0,  # Sem folga
                [max_paradas_por_veiculo] * num_veiculos,  # Capacidade por veículo
                True,  # Começa em 0
                'Capacity'
            )
            
            # Adiciona dimensão de distância para balanceamento
            routing.AddDimension(
                transit_callback_index,
                0,  # Sem folga
                999999999,  # Máximo de distância (sem limite prático)
                True,  # Começa em 0
                'Distance'
            )
            distance_dimension = routing.GetDimensionOrDie('Distance')
            
            # Tenta balancear distâncias entre veículos (opcional)
            # distance_dimension.SetGlobalSpanCostCoefficient(100)
            
            # 5. CONFIGURA ESTRATÉGIA DE BUSCA
            search_parameters = pywrapcp.DefaultRoutingSearchParameters()
            search_parameters.first_solution_strategy = (
                routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
            )
            search_parameters.local_search_metaheuristic = (
                routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
            )
            search_parameters.time_limit.seconds = 30  # Limite de 30 segundos
            
            # 6. RESOLVE
            logger.info("Resolvendo VRP com OR-Tools...")
            solution = routing.SolveWithParameters(search_parameters)
            
            if not solution:
                logger.warning("OR-Tools não encontrou solução, tentando heurística simples...")
                # Fallback: divide manualmente por proximidade
                return self._fallback_clustering(
                    paradas_validas, locais_validos, coordenadas, matriz_distancias,
                    base, num_veiculos, max_paradas_por_veiculo, hora_saida, retornar_base
                )
            
            # 7. EXTRAI ROTAS DA SOLUÇÃO
            logger.info("Extraindo rotas da solução...")
            rotas = []
            distancia_total_global = 0
            
            for vehicle_id in range(num_veiculos):
                rota_indices = []
                index = routing.Start(vehicle_id)
                
                while not routing.IsEnd(index):
                    node = manager.IndexToNode(index)
                    rota_indices.append(node)
                    index = solution.Value(routing.NextVar(index))
                
                # Adiciona retorno à base
                if retornar_base:
                    rota_indices.append(0)
                
                # Só considera rotas não vazias (mais que só a base)
                if len(rota_indices) > 2 or (len(rota_indices) == 2 and rota_indices[0] != rota_indices[1]):
                    # Monta rota formatada
                    rota_formatada = self._formatar_rota(
                        rota_indices=rota_indices,
                        locais=locais_validos,
                        paradas=paradas_validas,
                        matriz_distancias=matriz_distancias,
                        base=base,
                        hora_saida=hora_saida,
                        vehicle_id=vehicle_id
                    )
                    
                    if rota_formatada['paradas_count'] > 0:
                        rotas.append(rota_formatada)
                        distancia_total_global += rota_formatada['distancia_total_km']
            
            # 8. RESULTADO
            logger.info(f"OR-Tools: {len(rotas)} rotas criadas, {distancia_total_global:.2f} km total")
            
            return {
                'success': True,
                'rotas': rotas,
                'num_rotas': len(rotas),
                'num_veiculos_usados': len(rotas),
                'distancia_total_km': round(distancia_total_global, 2),
                'paradas_totais': len(paradas_validas),
                'paradas_por_rota': [r['paradas_count'] for r in rotas],
                'algoritmo': 'OR-Tools VRP (GUIDED_LOCAL_SEARCH)',
                'base': base
            }
            
        except Exception as e:
            logger.error(f"Erro no OR-Tools: {e}", exc_info=True)
            return {'success': False, 'error': str(e)}
    
    def _formatar_rota(
        self,
        rota_indices: List[int],
        locais: List[str],
        paradas: List[Dict],
        matriz_distancias: List[List[int]],
        base: str,
        hora_saida: str,
        vehicle_id: int
    ) -> Dict:
        """Formata uma rota para o formato de saída padrão."""
        sequencia = []
        hora_atual = datetime.strptime(hora_saida, "%H:%M")
        distancia_total = 0
        tempo_total = 0
        paradas_count = 0
        
        for i, idx in enumerate(rota_indices):
            local = locais[idx]
            
            if i == 0:
                # Base de saída
                sequencia.append({
                    'ordem': 0,
                    'local': local,
                    'tipo': 'base',
                    'distancia_anterior_km': 0,
                    'tempo_anterior_min': 0,
                    'distancia_acumulada_km': 0,
                    'horario_chegada': hora_saida
                })
            else:
                # Calcula distância do ponto anterior
                idx_anterior = rota_indices[i - 1]
                dist_metros = matriz_distancias[idx_anterior][idx]
                dist_km = dist_metros / 1000
                tempo_min = int(dist_km / 60 * 60)  # Assume 60 km/h média
                
                distancia_total += dist_km
                tempo_total += tempo_min
                hora_atual += timedelta(minutes=tempo_min)
                
                # Determina tipo da parada
                if idx == 0:  # Retorno à base
                    tipo = 'base'
                else:
                    tipo = paradas[idx - 1].get('tipo', 'entrega')
                    paradas_count += 1
                
                sequencia.append({
                    'ordem': i,
                    'local': local,
                    'tipo': tipo,
                    'distancia_anterior_km': round(dist_km, 2),
                    'tempo_anterior_min': tempo_min,
                    'distancia_acumulada_km': round(distancia_total, 2),
                    'horario_chegada': hora_atual.strftime("%H:%M")
                })
        
        # Gera link do Google Maps
        link_maps = self._gerar_link_google_maps(sequencia, base)
        
        # Formata tempo total
        horas = tempo_total // 60
        minutos = tempo_total % 60
        tempo_formatado = f"{horas}h{minutos}min"
        
        return {
            'nome': f'Rota {vehicle_id + 1}',
            'vehicle_id': vehicle_id,
            'sequencia_otimizada': sequencia,
            'paradas_count': paradas_count,
            'distancia_total_km': round(distancia_total, 2),
            'tempo_total_min': tempo_total,
            'tempo_formatado': tempo_formatado,
            'link_google_maps': link_maps,
            'base': base
        }
    
    def _gerar_link_google_maps(self, sequencia: List[Dict], base: str) -> str:
        """Gera link do Google Maps para a rota."""
        waypoints = []
        for p in sequencia[1:-1]:  # Exclui base inicial e final
            if p['tipo'] != 'base':
                waypoints.append(p['local'])
        
        origem = urllib.parse.quote(base)
        destino = urllib.parse.quote(base)
        
        if waypoints:
            # Limita a 20 waypoints para não estourar URL
            if len(waypoints) > 20:
                waypoints = waypoints[:20]
                logger.warning("Link do Maps limitado a 20 waypoints")
            
            waypoints_str = "/".join([urllib.parse.quote(w) for w in waypoints])
            url = f"https://www.google.com/maps/dir/{origem}/{waypoints_str}/{destino}"
        else:
            url = f"https://www.google.com/maps/dir/{origem}/{destino}"
        
        return url
    
    def _fallback_clustering(
        self,
        paradas: List[Dict],
        locais: List[str],
        coordenadas: Dict,
        matriz_distancias: List[List[int]],
        base: str,
        num_veiculos: int,
        max_paradas: int,
        hora_saida: str,
        retornar_base: bool
    ) -> Dict:
        """
        Fallback: clustering manual por proximidade quando OR-Tools falha.
        Usa algoritmo guloso de clustering baseado em distância à base.
        """
        logger.info("Usando fallback: clustering por proximidade...")
        
        # Ordena paradas por distância à base
        paradas_com_dist = []
        for i, p in enumerate(paradas):
            idx = i + 1  # +1 porque 0 é a base
            dist_base = matriz_distancias[0][idx]
            paradas_com_dist.append((i, p, dist_base))
        
        paradas_com_dist.sort(key=lambda x: x[2])
        
        # Divide em clusters
        clusters = []
        cluster_atual = []
        
        for i, p, dist in paradas_com_dist:
            if len(cluster_atual) >= max_paradas:
                clusters.append(cluster_atual)
                cluster_atual = []
            cluster_atual.append((i, p))
        
        if cluster_atual:
            clusters.append(cluster_atual)
        
        # Formata cada cluster como rota
        rotas = []
        distancia_total_global = 0
        
        for cluster_id, cluster in enumerate(clusters):
            # Ordena cluster por nearest neighbor simples
            rota_indices = [0]  # Começa na base
            visitados = set()
            ultimo_idx = 0
            
            while len(visitados) < len(cluster):
                menor_dist = float('inf')
                proximo = None
                
                for i, p in cluster:
                    if i not in visitados:
                        idx = i + 1
                        dist = matriz_distancias[ultimo_idx][idx]
                        if dist < menor_dist:
                            menor_dist = dist
                            proximo = i
                
                if proximo is not None:
                    visitados.add(proximo)
                    rota_indices.append(proximo + 1)
                    ultimo_idx = proximo + 1
            
            if retornar_base:
                rota_indices.append(0)
            
            # Formata rota
            rota = self._formatar_rota(
                rota_indices=rota_indices,
                locais=locais,
                paradas=paradas,
                matriz_distancias=matriz_distancias,
                base=base,
                hora_saida=hora_saida,
                vehicle_id=cluster_id
            )
            
            rotas.append(rota)
            distancia_total_global += rota['distancia_total_km']
        
        return {
            'success': True,
            'rotas': rotas,
            'num_rotas': len(rotas),
            'num_veiculos_usados': len(rotas),
            'distancia_total_km': round(distancia_total_global, 2),
            'paradas_totais': len(paradas),
            'paradas_por_rota': [r['paradas_count'] for r in rotas],
            'algoritmo': 'Fallback Clustering (Nearest Neighbor)',
            'base': base
        }
    
    def roteirizar_simples(
        self,
        paradas: List[Dict],
        base: str,
        retornar_base: bool = True,
        hora_saida: str = "08:00"
    ) -> Dict:
        """
        Roteiriza uma única rota (sem múltiplos veículos).
        Wrapper para manter compatibilidade com API antiga.
        """
        return self.roteirizar_multiplos_veiculos(
            paradas=paradas,
            base=base,
            num_veiculos=1,
            max_paradas_por_veiculo=999,  # Sem limite
            retornar_base=retornar_base,
            hora_saida=hora_saida
        )


# ============================================================================
# FUNÇÃO DE CONVENIÊNCIA PARA INTEGRAÇÃO
# ============================================================================

def criar_roteirizador_ortools(api_key: str) -> RoteirizadorORTools:
    """
    Cria instância do RoteirizadorORTools.
    
    Args:
        api_key: Chave da API do Google Maps
    
    Returns:
        Instância configurada
    """
    geocoding = GeocodingService(api_key=api_key)
    return RoteirizadorORTools(geocoding_service=geocoding)