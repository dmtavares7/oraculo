#!/usr/bin/env python3
"""
Orquestrador Principal
Coordena todas as integrações e análises
"""

from typing import Dict, List, Optional, Any
from pathlib import Path
from loguru import logger
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    logger.warning("Pandas não instalado. Algumas funcionalidades podem estar limitadas.")

try:
    from tqdm import tqdm
except ImportError:
    # Fallback simples se tqdm não estiver disponível
    def tqdm(iterable, *args, **kwargs):
        return iterable

from config import settings
from data_loader import DataLoader
from google_maps_client import GoogleMapsClient
from antt_calculator import ANTTCalculator
from fipe_client import FIPEClient
from ai_analyzer import AIAnalyzer
from benchmark_analyzer import BenchmarkAnalyzer
from crew_analyzer import CrewAnalyzerWrapper
from framework_orchestrator import FrameworkOrchestrator


class LogisticsOrchestrator:
    """Orquestrador principal do sistema"""
    
    def __init__(self):
        """Inicializa o orquestrador com todos os clientes"""
        # Valida configurações
        is_valid, errors = settings.validate()
        if not is_valid:
            logger.warning(f"Configurações com avisos: {', '.join(errors)}")
        
        # Inicializa componentes
        self.data_loader = DataLoader(settings.DATA_DIR)
        self.google_maps = GoogleMapsClient(
            api_key=settings.GOOGLE_MAPS_API_KEY,
            cache_ttl=settings.CACHE_TTL
        ) if settings.GOOGLE_MAPS_API_KEY else None
        self.antt = ANTTCalculator(
            api_key=settings.ANTT_API_KEY,
            cache_ttl=settings.CACHE_TTL
        )
        self.fipe = FIPEClient(cache_ttl=settings.CACHE_TTL)
        
        # Inicializa IA se configurada
        self.ai_analyzer = None
        if settings.ENABLE_AI_ANALYSIS:
            try:
                self.ai_analyzer = AIAnalyzer(
                    provider=settings.AI_PROVIDER,
                    openai_api_key=settings.OPENAI_API_KEY,
                    openai_model=settings.OPENAI_MODEL,
                    anthropic_api_key=settings.ANTHROPIC_API_KEY,
                    anthropic_model=settings.ANTHROPIC_MODEL,
                    gemini_api_key=settings.GEMINI_API_KEY,
                    gemini_model=settings.GEMINI_MODEL,
                    ollama_base_url=settings.OLLAMA_BASE_URL,
                    ollama_model=settings.OLLAMA_MODEL
                )
                if self.ai_analyzer.provider_instance:
                    logger.info("IA Analyzer inicializado")
            except Exception as e:
                logger.warning(f"Erro ao inicializar IA: {e}")
        
        # Inicializa analisador de benchmarks
        self.benchmark_analyzer = BenchmarkAnalyzer(ai_analyzer=self.ai_analyzer)
        
        # Inicializa CrewAI se habilitado
        self.crew_analyzer = None
        if settings.ENABLE_CREWAI:
            try:
                # Prepara configuração LLM para CrewAI
                llm_config = self._prepare_crewai_llm_config()
                self.crew_analyzer = CrewAnalyzerWrapper(llm_config=llm_config)
                if self.crew_analyzer.is_available():
                    logger.info("CrewAI multi-agente inicializado")
                else:
                    logger.warning("CrewAI não disponível (não instalado ou configurado)")
            except Exception as e:
                logger.warning(f"Erro ao inicializar CrewAI: {e}")
        
        # Inicializa orquestrador inteligente de frameworks
        self.framework_orchestrator = FrameworkOrchestrator(
            ai_analyzer=self.ai_analyzer,
            crew_analyzer=self.crew_analyzer
        )
        
        logger.info("Orquestrador inicializado")
    
    def _prepare_crewai_llm_config(self) -> Dict[str, Any]:
        """Prepara configuração LLM para CrewAI"""
        provider = settings.CREWAI_LLM_PROVIDER or settings.AI_PROVIDER
        
        config = {
            'provider': provider
        }
        
        if provider == 'openai' and settings.OPENAI_API_KEY:
            config.update({
                'model': settings.OPENAI_MODEL,
                'api_key': settings.OPENAI_API_KEY
            })
        elif provider == 'anthropic' and settings.ANTHROPIC_API_KEY:
            config.update({
                'model': settings.ANTHROPIC_MODEL,
                'api_key': settings.ANTHROPIC_API_KEY
            })
        elif provider == 'gemini' and settings.GEMINI_API_KEY:
            config.update({
                'model': settings.GEMINI_MODEL,
                'api_key': settings.GEMINI_API_KEY
            })
        
        return config
    
    def process_transport_data(
        self,
        transport_df: pd.DataFrame,
        vehicles_df: Optional[pd.DataFrame] = None
    ) -> Dict[str, Any]:
        """
        Processa dados de transporte completo
        
        Args:
            transport_df: DataFrame com dados de transporte
            vehicles_df: DataFrame com dados de veículos (opcional)
        
        Returns:
            Dict com resultados completos
        """
        if transport_df.empty:
            return {
                'success': False,
                'error': 'DataFrame de transporte vazio'
            }
        
        logger.info(f"Processando {len(transport_df)} rotas de transporte")
        
        results = []
        errors = []
        
        # Processa cada rota
        for idx, row in tqdm(transport_df.iterrows(), total=len(transport_df), desc="Processando rotas"):
            try:
                origem = str(row.get('origem', ''))
                destino = str(row.get('destino', ''))
                tipo_carga = str(row.get('tipo_carga', 'geral'))
                peso_kg = row.get('peso_kg', None)
                volume_m3 = row.get('volume_m3', None)
                tipo_veiculo = str(row.get('tipo_veiculo', 'truck'))
                
                if not origem or not destino:
                    errors.append(f"Linha {idx}: origem ou destino ausente")
                    continue
                
                # 1. Calcula distância e rota (Google Maps)
                route_data = None
                if self.google_maps:
                    route_data = self.google_maps.calculate_distance(
                        origin=origem,
                        destination=destino,
                        mode='driving'
                    )
                    
                    if not route_data.get('success'):
                        errors.append(f"Linha {idx}: Erro ao calcular rota - {route_data.get('error')}")
                        continue
                else:
                    # Fallback: estimativa simples (não recomendado)
                    logger.warning("Google Maps não configurado, usando estimativa")
                    route_data = {
                        'success': True,
                        'distance_km': 100,  # placeholder
                        'duration_minutes': 60,
                        'error': 'Google Maps não configurado'
                    }
                
                distance_km = route_data.get('distance_km', 0)
                
                # 2. Calcula custo ANTT
                cost_data = self.antt.calculate_cost(
                    distance_km=distance_km,
                    tipo_veiculo=tipo_veiculo,
                    tipo_carga=tipo_carga,
                    peso_kg=float(peso_kg) if pd.notna(peso_kg) else None,
                    volume_m3=float(volume_m3) if pd.notna(volume_m3) else None
                )
                
                # 3. Monta resultado
                result = {
                    'id': idx,
                    'origem': origem,
                    'destino': destino,
                    'distancia_km': distance_km,
                    'duracao_minutos': route_data.get('duration_minutes', 0),
                    'tipo_veiculo': tipo_veiculo,
                    'tipo_carga': tipo_carga,
                    'peso_kg': peso_kg,
                    'volume_m3': volume_m3,
                    'custo_total': cost_data.get('custo_total', 0),
                    'custo_km': cost_data.get('custo_ajustado_km', 0),
                    'sobrecarga': cost_data.get('sobrecarga', False),
                    'route_data': route_data,
                    'cost_data': cost_data
                }
                
                results.append(result)
                
            except Exception as e:
                logger.error(f"Erro ao processar linha {idx}: {e}")
                errors.append(f"Linha {idx}: {str(e)}")
        
        return {
            'success': True,
            'total_rotas': len(transport_df),
            'processadas': len(results),
            'erros': len(errors),
            'results': results,
            'errors': errors
        }
    
    def analyze_vehicles(
        self,
        vehicles_df: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Analisa veículos e consulta valores FIPE
        
        Args:
            vehicles_df: DataFrame com dados de veículos
        
        Returns:
            Dict com análise de veículos
        """
        if vehicles_df.empty:
            return {
                'success': False,
                'error': 'DataFrame de veículos vazio'
            }
        
        logger.info(f"Analisando {len(vehicles_df)} veículos")
        
        results = []
        errors = []
        
        for idx, row in tqdm(vehicles_df.iterrows(), total=len(vehicles_df), desc="Consultando FIPE"):
            try:
                marca = str(row.get('marca', ''))
                modelo = str(row.get('modelo', ''))
                ano = row.get('ano', None)
                tipo = str(row.get('tipo', 'carros')).lower()
                
                if not marca or not modelo:
                    errors.append(f"Linha {idx}: marca ou modelo ausente")
                    continue
                
                # Consulta FIPE
                fipe_data = self.fipe.search_vehicle(
                    marca=marca,
                    modelo=modelo,
                    ano=int(ano) if pd.notna(ano) else None,
                    vehicle_type=tipo if tipo in ['carros', 'motos', 'caminhoes'] else 'carros'
                )
                
                result = {
                    'id': idx,
                    'marca': marca,
                    'modelo': modelo,
                    'ano': ano,
                    'tipo': tipo,
                    'fipe_data': fipe_data,
                    'valor_fipe': fipe_data.get('preco_fipe', {}).get('valor_numerico', 0) if fipe_data.get('success') else 0
                }
                
                results.append(result)
                
            except Exception as e:
                logger.error(f"Erro ao processar veículo linha {idx}: {e}")
                errors.append(f"Linha {idx}: {str(e)}")
        
        return {
            'success': True,
            'total_veiculos': len(vehicles_df),
            'processados': len(results),
            'erros': len(errors),
            'results': results,
            'errors': errors
        }
    
    def generate_benchmarks(
        self,
        transport_results: Dict[str, Any],
        vehicles_results: Optional[Dict[str, Any]] = None,
        analysis_type: Optional[str] = None,
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Gera benchmarks e análises comparativas
        
        Args:
            transport_results: Resultados do processamento de transporte
            vehicles_results: Resultados da análise de veículos (opcional)
            analysis_type: Tipo de análise ('custo', 'distancia', 'veiculo', 'rota', 
                          'otimizacao', 'comparacao', 'tendencia', 'recomendacao', 'custom')
            custom_query: Query customizada para análise com IA (se analysis_type='custom')
        
        Returns:
            Dict com benchmarks e análises
        """
        logger.info("Gerando benchmarks e análises")
        
        benchmarks = {
            'transport_benchmarks': {},
            'vehicle_benchmarks': {},
            'recommendations': []
        }
        
        # Benchmarks de transporte
        if transport_results.get('success') and transport_results.get('results'):
            results = transport_results['results']
            
            if results:
                # Estatísticas gerais
                custos = [r['custo_total'] for r in results]
                distancias = [r['distancia_km'] for r in results]
                duracoes = [r['duracao_minutos'] for r in results]
                
                benchmarks['transport_benchmarks'] = {
                    'total_rotas': len(results),
                    'distancia_total_km': sum(distancias),
                    'distancia_media_km': sum(distancias) / len(distancias) if distancias else 0,
                    'distancia_min_km': min(distancias) if distancias else 0,
                    'distancia_max_km': max(distancias) if distancias else 0,
                    'custo_total': sum(custos),
                    'custo_medio': sum(custos) / len(custos) if custos else 0,
                    'custo_min': min(custos) if custos else 0,
                    'custo_max': max(custos) if custos else 0,
                    'custo_medio_km': sum(custos) / sum(distancias) if sum(distancias) > 0 else 0,
                    'duracao_total_minutos': sum(duracoes),
                    'duracao_media_minutos': sum(duracoes) / len(duracoes) if duracoes else 0,
                    'rotas_com_sobrecarga': sum(1 for r in results if r.get('sobrecarga', False))
                }
                
                # Análise por tipo de veículo
                by_vehicle = {}
                for r in results:
                    veiculo = r.get('tipo_veiculo', 'desconhecido')
                    if veiculo not in by_vehicle:
                        by_vehicle[veiculo] = {'rotas': [], 'custos': []}
                    by_vehicle[veiculo]['rotas'].append(r)
                    by_vehicle[veiculo]['custos'].append(r['custo_total'])
                
                vehicle_stats = {}
                for veiculo, data in by_vehicle.items():
                    vehicle_stats[veiculo] = {
                        'total_rotas': len(data['rotas']),
                        'custo_total': sum(data['custos']),
                        'custo_medio': sum(data['custos']) / len(data['custos']) if data['custos'] else 0
                    }
                
                benchmarks['transport_benchmarks']['por_tipo_veiculo'] = vehicle_stats
                
                # Recomendações
                if vehicle_stats:
                    melhor_veiculo = min(vehicle_stats.items(), key=lambda x: x[1]['custo_medio'])
                    benchmarks['recommendations'].append({
                        'tipo': 'otimizacao_veiculo',
                        'mensagem': f"Tipo de veículo com melhor custo médio: {melhor_veiculo[0]} (R$ {melhor_veiculo[1]['custo_medio']:.2f}/rota)",
                        'detalhes': melhor_veiculo[1]
                    })
        
        # Benchmarks de veículos
        if vehicles_results and vehicles_results.get('success') and vehicles_results.get('results'):
            results = vehicles_results['results']
            
            if results:
                valores = [r['valor_fipe'] for r in results if r['valor_fipe'] > 0]
                
                benchmarks['vehicle_benchmarks'] = {
                    'total_veiculos': len(results),
                    'valor_total_fipe': sum(valores),
                    'valor_medio_fipe': sum(valores) / len(valores) if valores else 0,
                    'valor_min_fipe': min(valores) if valores else 0,
                    'valor_max_fipe': max(valores) if valores else 0
                }
        
        # Adiciona análise de IA se disponível
        ai_insights = {}
        if self.ai_analyzer and self.ai_analyzer.provider_instance:
            try:
                logger.info("Gerando insights com IA...")
                ai_transport = self.ai_analyzer.analyze_transport_data(
                    transport_results.get('results', []) if transport_results.get('success') else []
                )
                ai_recommendations = self.ai_analyzer.generate_recommendations(benchmarks)
                
                ai_insights = {
                    'transport_analysis': ai_transport,
                    'recommendations': ai_recommendations
                }
            except Exception as e:
                logger.warning(f"Erro ao gerar insights de IA: {e}")
        
        # Análise inteligente de benchmarks se solicitada
        # Usa orquestrador de frameworks para escolher o melhor método
        intelligent_analysis = None
        if analysis_type:
            try:
                logger.info(f"Gerando análise inteligente: {analysis_type}")
                data_for_analysis = {
                    'transport_results': transport_results,
                    'vehicles_results': vehicles_results,
                    'benchmarks': benchmarks
                }
                
                # Usa orquestrador inteligente que escolhe o melhor framework
                intelligent_analysis = self.framework_orchestrator.analyze(
                    request_type=analysis_type,
                    data=data_for_analysis,
                    custom_query=custom_query,
                    force_framework='auto'  # Deixa o orquestrador decidir
                )
                
                # Se a análise inteligente falhou, adiciona aviso mas não quebra o processo
                if not intelligent_analysis.get('success'):
                    logger.warning(f"Análise inteligente retornou erro: {intelligent_analysis.get('error')}")
            except Exception as e:
                logger.error(f"Erro na análise inteligente: {e}", exc_info=True)
                intelligent_analysis = {
                    'success': False,
                    'error': str(e),
                    'tipo': analysis_type
                }
        
        # Sempre retorna benchmarks básicos, mesmo se análise inteligente falhar
        result = {
            'success': True,
            'benchmarks': benchmarks,
            'timestamp': pd.Timestamp.now().isoformat()
        }
        
        # Adiciona insights de IA se disponíveis
        if ai_insights:
            result['ai_insights'] = ai_insights
        
        # Adiciona análise inteligente se foi solicitada
        # O framework_orchestrator já escolheu o melhor framework (CrewAI, LangChain, ou direto)
        if intelligent_analysis is not None:
            result['intelligent_analysis'] = intelligent_analysis
            # Inclui informação sobre qual framework foi usado
            if 'framework_used' in intelligent_analysis:
                result['framework_info'] = {
                    'used': intelligent_analysis.get('framework_used'),
                    'reason': intelligent_analysis.get('framework_reason', 'N/A')
                }
        
        return result
    
    def process_all(self) -> Dict[str, Any]:
        """
        Processa todos os dados disponíveis
        
        Returns:
            Dict com todos os resultados
        """
        logger.info("Iniciando processamento completo")
        
        # Carrega dados
        all_data = self.data_loader.load_all()
        
        # Processa transporte
        transport_results = {}
        if not all_data['transporte'].empty:
            transport_results = self.process_transport_data(all_data['transporte'])
        
        # Processa veículos
        vehicles_results = {}
        if not all_data['veiculos'].empty:
            vehicles_results = self.analyze_vehicles(all_data['veiculos'])
        
        # Gera benchmarks (sem análise específica, apenas benchmarks gerais)
        benchmarks = self.generate_benchmarks(
            transport_results, 
            vehicles_results,
            analysis_type=None  # Sempre gera benchmarks básicos
        )
        
        return {
            'success': True,
            'transport_results': transport_results,
            'vehicles_results': vehicles_results,
            'benchmarks': benchmarks,
            'data_summary': {
                'transporte_registros': len(all_data['transporte']),
                'veiculos_registros': len(all_data['veiculos']),
                'entregas_registros': len(all_data['entregas'])
            }
        }
