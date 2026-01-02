#!/usr/bin/env python3
"""
Analisador Inteligente de Benchmarks
Trata diferentes tipos de solicitações e análises de forma flexível
"""

from typing import Dict, List, Optional, Any, Callable
from loguru import logger
import pandas as pd
from datetime import datetime


class BenchmarkAnalyzer:
    """Analisador flexível de benchmarks que trata diferentes tipos de solicitações"""
    
    def __init__(self, ai_analyzer=None):
        """
        Inicializa o analisador de benchmarks
        
        Args:
            ai_analyzer: Instância opcional de AIAnalyzer para análises com IA
        """
        self.ai_analyzer = ai_analyzer
        self.analysis_handlers = {
            'custo': self._analyze_costs,
            'distancia': self._analyze_distances,
            'veiculo': self._analyze_vehicles,
            'rota': self._analyze_routes,
            'otimizacao': self._analyze_optimization,
            'comparacao': self._analyze_comparison,
            'tendencia': self._analyze_trends,
            'recomendacao': self._analyze_recommendations
        }
    
    def analyze(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analisa benchmarks baseado no tipo de solicitação
        
        Args:
            request_type: Tipo de análise ('custo', 'distancia', 'veiculo', 'rota', 
                         'otimizacao', 'comparacao', 'tendencia', 'recomendacao', 'custom')
            data: Dados para análise (transport_results, vehicles_results, benchmarks)
            custom_query: Query customizada para análise com IA (se request_type='custom')
        
        Returns:
            Dict com resultados da análise
        """
        request_type = request_type.lower()
        
        if request_type == 'custom' and custom_query:
            return self._analyze_custom(custom_query, data)
        
        if request_type in self.analysis_handlers:
            handler = self.analysis_handlers[request_type]
            return handler(data)
        else:
            # Análise geral se tipo não especificado
            return self._analyze_general(data)
    
    def _analyze_costs(self, data: Dict) -> Dict:
        """Análise focada em custos"""
        results = data.get('transport_results', {}).get('results', [])
        benchmarks = data.get('benchmarks', {}).get('benchmarks', {})
        
        if not results:
            return {'success': False, 'error': 'Nenhum dado de transporte disponível'}
        
        df = pd.DataFrame(results)
        
        # Valida colunas necessárias
        if 'custo_total' not in df.columns or 'distancia_km' not in df.columns:
            return {'success': False, 'error': 'Dados incompletos: faltam colunas custo_total ou distancia_km'}
        
        # Calcula custo por km de forma segura
        df_valid = df[df['distancia_km'] > 0].copy()
        custo_por_km = float((df_valid['custo_total'] / df_valid['distancia_km']).mean()) if len(df_valid) > 0 else 0.0
        
        analysis = {
            'success': True,
            'tipo': 'custo',
            'estatisticas': {
                'custo_total': float(df['custo_total'].sum()),
                'custo_medio': float(df['custo_total'].mean()),
                'custo_mediano': float(df['custo_total'].median()),
                'custo_min': float(df['custo_total'].min()),
                'custo_max': float(df['custo_total'].max()),
                'desvio_padrao': float(df['custo_total'].std()) if len(df) > 1 else 0.0,
                'custo_por_km_medio': custo_por_km,
                'total_rotas': len(df),
                'rotas_validas': len(df_valid)
            },
            'por_tipo_veiculo': {},
            'por_tipo_carga': {},
            'insights': [],
            'alertas': []
        }
        
        # Análise por tipo de veículo
        if 'tipo_veiculo' in df.columns:
            for veiculo in df['tipo_veiculo'].unique():
                veiculo_df = df[df['tipo_veiculo'] == veiculo]
                analysis['por_tipo_veiculo'][veiculo] = {
                    'custo_total': float(veiculo_df['custo_total'].sum()),
                    'custo_medio': float(veiculo_df['custo_total'].mean()),
                    'quantidade_rotas': len(veiculo_df)
                }
        
        # Análise por tipo de carga
        if 'tipo_carga' in df.columns:
            for carga in df['tipo_carga'].unique():
                carga_df = df[df['tipo_carga'] == carga]
                analysis['por_tipo_carga'][carga] = {
                    'custo_total': float(carga_df['custo_total'].sum()),
                    'custo_medio': float(carga_df['custo_total'].mean()),
                    'quantidade_rotas': len(carga_df)
                }
        
        # Insights básicos
        if analysis['por_tipo_veiculo']:
            melhor_veiculo = min(analysis['por_tipo_veiculo'].items(), 
                               key=lambda x: x[1]['custo_medio'])
            pior_veiculo = max(analysis['por_tipo_veiculo'].items(), 
                              key=lambda x: x[1]['custo_medio'])
            
            analysis['insights'].append({
                'tipo': 'melhor_veiculo',
                'mensagem': f"Veículo mais econômico: {melhor_veiculo[0]}",
                'custo_medio': melhor_veiculo[1]['custo_medio'],
                'quantidade_rotas': melhor_veiculo[1]['quantidade_rotas']
            })
            
            if melhor_veiculo[0] != pior_veiculo[0]:
                diferenca = pior_veiculo[1]['custo_medio'] - melhor_veiculo[1]['custo_medio']
                economia_potencial = diferenca * melhor_veiculo[1]['quantidade_rotas']
                analysis['insights'].append({
                    'tipo': 'oportunidade',
                    'mensagem': f"Economia potencial usando {melhor_veiculo[0]} em vez de {pior_veiculo[0]}",
                    'economia_estimada': float(economia_potencial)
                })
        
        # Alertas
        if analysis['estatisticas']['desvio_padrao'] > analysis['estatisticas']['custo_medio'] * 0.5:
            analysis['alertas'].append({
                'tipo': 'alta_variabilidade',
                'mensagem': 'Alta variabilidade nos custos detectada - revisar critérios de precificação'
            })
        
        # Análise com IA se disponível
        if self.ai_analyzer and self.ai_analyzer.provider_instance:
            try:
                ai_result = self.ai_analyzer.provider_instance.analyze(
                    "Analise os dados de custo fornecidos e identifique oportunidades de economia",
                    analysis
                )
                if ai_result.get('success'):
                    analysis['ai_insights'] = ai_result.get('result', {})
            except Exception as e:
                logger.warning(f"Erro ao gerar insights de IA: {e}")
        
        return analysis
    
    def _analyze_distances(self, data: Dict) -> Dict:
        """Análise focada em distâncias"""
        results = data.get('transport_results', {}).get('results', [])
        
        if not results:
            return {'success': False, 'error': 'Nenhum dado de transporte disponível'}
        
        df = pd.DataFrame(results)
        
        if 'distancia_km' not in df.columns:
            return {'success': False, 'error': 'Coluna distancia_km não encontrada'}
        
        analysis = {
            'success': True,
            'tipo': 'distancia',
            'estatisticas': {
                'distancia_total_km': float(df['distancia_km'].sum()),
                'distancia_media_km': float(df['distancia_km'].mean()),
                'distancia_mediana_km': float(df['distancia_km'].median()),
                'distancia_min_km': float(df['distancia_km'].min()),
                'distancia_max_km': float(df['distancia_km'].max()),
                'desvio_padrao_km': float(df['distancia_km'].std()) if len(df) > 1 else 0.0,
                'total_rotas': len(df)
            },
            'rotas_mais_longas': [],
            'rotas_mais_curtas': [],
            'insights': []
        }
        
        # Top 5 rotas mais longas
        if len(df) > 0:
            top_longas = df.nlargest(min(5, len(df)), 'distancia_km')
            if 'origem' in top_longas.columns and 'destino' in top_longas.columns:
                analysis['rotas_mais_longas'] = top_longas[['origem', 'destino', 'distancia_km']].to_dict('records')
            
            # Top 5 rotas mais curtas
            top_curtas = df.nsmallest(min(5, len(df)), 'distancia_km')
            if 'origem' in top_curtas.columns and 'destino' in top_curtas.columns:
                analysis['rotas_mais_curtas'] = top_curtas[['origem', 'destino', 'distancia_km']].to_dict('records')
            
            # Insights
            if analysis['estatisticas']['distancia_max_km'] > analysis['estatisticas']['distancia_media_km'] * 2:
                analysis['insights'].append({
                    'tipo': 'rota_extrema',
                    'mensagem': f"Rota mais longa ({analysis['estatisticas']['distancia_max_km']:.2f} km) é mais que o dobro da média",
                    'recomendacao': 'Considerar divisão da carga ou modal alternativo'
                })
        
        return analysis
    
    def _analyze_vehicles(self, data: Dict) -> Dict:
        """Análise focada em veículos"""
        vehicles_results = data.get('vehicles_results', {}).get('results', [])
        transport_results = data.get('transport_results', {}).get('results', [])
        
        analysis = {
            'success': True,
            'tipo': 'veiculo',
            'frota': {},
            'utilizacao': {},
            'recomendacoes': []
        }
        
        # Análise de frota
        if vehicles_results:
            df_vehicles = pd.DataFrame(vehicles_results)
            valores = [v['valor_fipe'] for v in vehicles_results if v.get('valor_fipe', 0) > 0]
            
            analysis['frota'] = {
                'total_veiculos': len(vehicles_results),
                'valor_total_fipe': sum(valores) if valores else 0,
                'valor_medio_fipe': sum(valores) / len(valores) if valores else 0
            }
        
        # Análise de utilização por tipo
        if transport_results:
            df_transport = pd.DataFrame(transport_results)
            if 'tipo_veiculo' in df_transport.columns:
                utilizacao = df_transport['tipo_veiculo'].value_counts().to_dict()
                analysis['utilizacao'] = utilizacao
        
        return analysis
    
    def _analyze_routes(self, data: Dict) -> Dict:
        """Análise focada em rotas"""
        results = data.get('transport_results', {}).get('results', [])
        
        if not results:
            return {'success': False, 'error': 'Nenhum dado de transporte disponível'}
        
        df = pd.DataFrame(results)
        
        analysis = {
            'success': True,
            'tipo': 'rota',
            'rotas_unicas': len(df[['origem', 'destino']].drop_duplicates()),
            'origens_mais_frequentes': {},
            'destinos_mais_frequentes': {},
            'rotas_mais_utilizadas': []
        }
        
        # Origens mais frequentes
        origens = df['origem'].value_counts().head(10).to_dict()
        analysis['origens_mais_frequentes'] = origens
        
        # Destinos mais frequentes
        destinos = df['destino'].value_counts().head(10).to_dict()
        analysis['destinos_mais_frequentes'] = destinos
        
        # Rotas mais utilizadas
        rotas = df.groupby(['origem', 'destino']).size().reset_index(name='frequencia')
        rotas = rotas.sort_values('frequencia', ascending=False).head(10)
        analysis['rotas_mais_utilizadas'] = rotas.to_dict('records')
        
        return analysis
    
    def _analyze_optimization(self, data: Dict) -> Dict:
        """Análise de otimização"""
        results = data.get('transport_results', {}).get('results', [])
        
        if not results:
            return {'success': False, 'error': 'Nenhum dado de transporte disponível'}
        
        df = pd.DataFrame(results)
        
        analysis = {
            'success': True,
            'tipo': 'otimizacao',
            'oportunidades': [],
            'recomendacoes': []
        }
        
        # Identifica rotas com sobrecarga
        if 'sobrecarga' in df.columns:
            sobrecarga = df[df['sobrecarga'] == True]
            if len(sobrecarga) > 0:
                analysis['oportunidades'].append({
                    'tipo': 'sobrecarga',
                    'quantidade': len(sobrecarga),
                    'descricao': f'{len(sobrecarga)} rotas com sobrecarga detectada',
                    'impacto': 'Ajustar carga ou tipo de veículo para evitar multas'
                })
        
        # Identifica rotas com custo/km alto
        if 'custo_total' in df.columns and 'distancia_km' in df.columns:
            # Evita divisão por zero
            df_valid = df[df['distancia_km'] > 0].copy()
            if len(df_valid) > 0:
                df_valid['custo_km'] = df_valid['custo_total'] / df_valid['distancia_km']
                custo_alto = df_valid[df_valid['custo_km'] > df_valid['custo_km'].quantile(0.75)]
                if len(custo_alto) > 0:
                    analysis['oportunidades'].append({
                        'tipo': 'custo_alto',
                        'quantidade': len(custo_alto),
                        'descricao': f'{len(custo_alto)} rotas com custo/km acima do percentil 75',
                        'custo_km_medio_alto': float(custo_alto['custo_km'].mean()),
                        'impacto': 'Revisar tipo de veículo ou otimizar rota para reduzir custos'
                    })
        
        # Análise com IA para recomendações
        if self.ai_analyzer and self.ai_analyzer.provider_instance:
            try:
                ai_result = self.ai_analyzer.generate_recommendations(data.get('benchmarks', {}))
                if ai_result.get('success'):
                    analysis['recomendacoes'] = ai_result.get('result', {}).get('recomendacoes', [])
            except Exception as e:
                logger.warning(f"Erro ao gerar recomendações de IA: {e}")
        
        return analysis
    
    def _analyze_comparison(self, data: Dict) -> Dict:
        """Análise comparativa"""
        results = data.get('transport_results', {}).get('results', [])
        
        if not results:
            return {'success': False, 'error': 'Nenhum dado de transporte disponível'}
        
        df = pd.DataFrame(results)
        
        analysis = {
            'success': True,
            'tipo': 'comparacao',
            'comparacoes': {},
            'insights': []
        }
        
        # Compara tipos de veículos
        if 'tipo_veiculo' in df.columns and 'custo_total' in df.columns:
            comparacao_veiculos = df.groupby('tipo_veiculo').agg({
                'custo_total': ['mean', 'sum', 'count'],
                'distancia_km': 'mean' if 'distancia_km' in df.columns else 'count',
                'duracao_minutos': 'mean' if 'duracao_minutos' in df.columns else 'count'
            })
            
            # Converte para dict mais legível
            veiculos_dict = {}
            for veiculo in comparacao_veiculos.index:
                veiculos_dict[veiculo] = {
                    'custo_medio': float(comparacao_veiculos.loc[veiculo, ('custo_total', 'mean')]),
                    'custo_total': float(comparacao_veiculos.loc[veiculo, ('custo_total', 'sum')]),
                    'quantidade_rotas': int(comparacao_veiculos.loc[veiculo, ('custo_total', 'count')])
                }
                if 'distancia_km' in df.columns:
                    veiculos_dict[veiculo]['distancia_media'] = float(comparacao_veiculos.loc[veiculo, ('distancia_km', 'mean')])
            
            analysis['comparacoes']['por_veiculo'] = veiculos_dict
            
            # Insight: melhor e pior veículo
            if len(veiculos_dict) > 1:
                melhor = min(veiculos_dict.items(), key=lambda x: x[1]['custo_medio'])
                pior = max(veiculos_dict.items(), key=lambda x: x[1]['custo_medio'])
                analysis['insights'].append({
                    'tipo': 'comparacao_veiculos',
                    'melhor': melhor[0],
                    'pior': pior[0],
                    'diferenca_percentual': ((pior[1]['custo_medio'] - melhor[1]['custo_medio']) / melhor[1]['custo_medio']) * 100
                })
        
        # Compara tipos de carga
        if 'tipo_carga' in df.columns and 'custo_total' in df.columns:
            comparacao_carga = df.groupby('tipo_carga').agg({
                'custo_total': ['mean', 'sum', 'count'],
                'distancia_km': 'mean' if 'distancia_km' in df.columns else 'count'
            })
            
            # Converte para dict mais legível
            carga_dict = {}
            for carga in comparacao_carga.index:
                carga_dict[carga] = {
                    'custo_medio': float(comparacao_carga.loc[carga, ('custo_total', 'mean')]),
                    'custo_total': float(comparacao_carga.loc[carga, ('custo_total', 'sum')]),
                    'quantidade_rotas': int(comparacao_carga.loc[carga, ('custo_total', 'count')])
                }
                if 'distancia_km' in df.columns:
                    carga_dict[carga]['distancia_media'] = float(comparacao_carga.loc[carga, ('distancia_km', 'mean')])
            
            analysis['comparacoes']['por_carga'] = carga_dict
        
        return analysis
    
    def _analyze_trends(self, data: Dict) -> Dict:
        """Análise de tendências"""
        # Esta análise seria mais útil com dados históricos
        # Por enquanto, faz análise básica
        results = data.get('transport_results', {}).get('results', [])
        
        if not results:
            return {'success': False, 'error': 'Nenhum dado de transporte disponível'}
        
        df = pd.DataFrame(results)
        
        analysis = {
            'success': True,
            'tipo': 'tendencia',
            'observacoes': []
        }
        
        # Identifica padrões básicos
        if 'distancia_km' in df.columns and 'custo_total' in df.columns:
            correlacao = df['distancia_km'].corr(df['custo_total'])
            analysis['observacoes'].append(
                f"Correlação distância-custo: {correlacao:.2f}"
            )
        
        return analysis
    
    def _analyze_recommendations(self, data: Dict) -> Dict:
        """Gera recomendações inteligentes"""
        benchmarks = data.get('benchmarks', {}).get('benchmarks', {})
        
        analysis = {
            'success': True,
            'tipo': 'recomendacao',
            'recomendacoes': []
        }
        
        # Recomendações baseadas em benchmarks
        transport_bm = benchmarks.get('transport_benchmarks', {})
        if transport_bm:
            por_veiculo = transport_bm.get('por_tipo_veiculo', {})
            if por_veiculo:
                melhor = min(por_veiculo.items(), key=lambda x: x[1].get('custo_medio', float('inf')))
                analysis['recomendacoes'].append({
                    'categoria': 'veiculo',
                    'mensagem': f"Considere usar mais veículos do tipo {melhor[0]} para reduzir custos",
                    'impacto_estimado': f"Economia potencial: R$ {melhor[1].get('custo_medio', 0):.2f}/rota"
                })
        
        # Análise com IA para recomendações avançadas
        if self.ai_analyzer and self.ai_analyzer.provider_instance:
            try:
                ai_result = self.ai_analyzer.generate_recommendations(benchmarks)
                if ai_result.get('success'):
                    ai_recs = ai_result.get('result', {}).get('recomendacoes', [])
                    analysis['recomendacoes'].extend(ai_recs)
            except Exception as e:
                logger.warning(f"Erro ao gerar recomendações de IA: {e}")
        
        return analysis
    
    def _analyze_general(self, data: Dict) -> Dict:
        """Análise geral quando tipo não especificado"""
        return {
            'success': True,
            'tipo': 'geral',
            'resumo': {
                'transport_results': len(data.get('transport_results', {}).get('results', [])),
                'vehicles_results': len(data.get('vehicles_results', {}).get('results', [])),
                'benchmarks_available': bool(data.get('benchmarks'))
            },
            'analises_disponiveis': list(self.analysis_handlers.keys())
        }
    
    def _analyze_custom(self, query: str, data: Dict) -> Dict:
        """Análise customizada usando IA"""
        if not self.ai_analyzer or not self.ai_analyzer.provider_instance:
            return {
                'success': False,
                'error': 'IA não configurada para análise customizada'
            }
        
        try:
            result = self.ai_analyzer.provider_instance.analyze(query, data)
            return {
                'success': result.get('success', False),
                'tipo': 'custom',
                'query': query,
                'resultado': result.get('result', {}),
                'provider': result.get('provider'),
                'model': result.get('model')
            }
        except Exception as e:
            logger.error(f"Erro na análise customizada: {e}")
            return {
                'success': False,
                'error': str(e)
            }
