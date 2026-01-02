#!/usr/bin/env python3
"""
Orquestrador Inteligente de Frameworks
Decide qual framework usar (CrewAI, LangChain, análise direta) baseado no tipo de tarefa
"""

from typing import Dict, List, Optional, Any, Literal
from loguru import logger
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from ai_analyzer import AIAnalyzer
from crew_analyzer import CrewAnalyzerWrapper
from benchmark_analyzer import BenchmarkAnalyzer


class FrameworkOrchestrator:
    """
    Orquestrador inteligente que escolhe o melhor framework para cada tarefa
    
    Decisões:
    - CrewAI: Tarefas complexas que precisam de múltiplos agentes especializados
    - LangChain: Tarefas que precisam de chains, memória, ou RAG
    - Análise Direta: Tarefas simples e rápidas
    - Paralelo: Quando múltiplas análises podem ser feitas simultaneamente
    """
    
    def __init__(self, ai_analyzer: Optional[AIAnalyzer] = None, crew_analyzer: Optional[CrewAnalyzerWrapper] = None):
        """
        Inicializa o orquestrador de frameworks
        
        Args:
            ai_analyzer: Instância de AIAnalyzer para análises diretas
            crew_analyzer: Instância de CrewAnalyzerWrapper para CrewAI
        """
        self.ai_analyzer = ai_analyzer
        self.crew_analyzer = crew_analyzer
        self.benchmark_analyzer = BenchmarkAnalyzer(ai_analyzer=ai_analyzer)
        
        # Mapeamento de tipos de tarefa para framework recomendado
        self.framework_rules = {
            # CrewAI é melhor para:
            'completa': 'crewai',  # Análise completa precisa de múltiplos agentes
            'estrategia': 'crewai',  # Estratégia precisa de colaboração
            'otimizacao_complexa': 'crewai',  # Otimização complexa precisa de especialistas
            'plano_acao': 'crewai',  # Planos precisam de múltiplas perspectivas
            
            # LangChain é melhor para:
            'rag': 'langchain',  # RAG precisa de LangChain
            'memoria': 'langchain',  # Tarefas com memória
            'chain': 'langchain',  # Chains de processamento
            'documentos': 'langchain',  # Processamento de documentos
            
            # Análise direta é melhor para:
            'custo': 'direct',  # Análise simples de custos
            'distancia': 'direct',  # Cálculos simples
            'veiculo': 'direct',  # Consultas simples
            'rota': 'direct',  # Análise básica de rotas
            'comparacao': 'direct',  # Comparações diretas
            'tendencia': 'direct',  # Análises estatísticas simples
            'recomendacao': 'direct',  # Recomendações baseadas em dados
            
            # Paralelo é melhor para:
            'multi_analise': 'parallel',  # Múltiplas análises independentes
            'batch': 'parallel',  # Processamento em lote
        }
        
        logger.info("Framework Orchestrator inicializado")
    
    def analyze(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None,
        force_framework: Optional[Literal['crewai', 'langchain', 'direct', 'parallel', 'auto']] = 'auto'
    ) -> Dict[str, Any]:
        """
        Analisa dados usando o melhor framework para a tarefa
        
        Args:
            request_type: Tipo de análise solicitada
            data: Dados para análise
            custom_query: Query customizada (opcional)
            force_framework: Forçar uso de um framework específico ('auto' para decisão automática)
        
        Returns:
            Dict com resultados e metadados sobre qual framework foi usado
        """
        # Decide qual framework usar
        if force_framework == 'auto':
            framework = self._decide_framework(request_type, data, custom_query)
        else:
            framework = force_framework
        
        logger.info(f"Usando framework: {framework} para análise: {request_type}")
        
        # Executa análise com o framework escolhido
        if framework == 'crewai':
            return self._analyze_with_crewai(request_type, data, custom_query)
        elif framework == 'langchain':
            return self._analyze_with_langchain(request_type, data, custom_query)
        elif framework == 'parallel':
            return self._analyze_parallel(request_type, data, custom_query)
        else:  # direct
            return self._analyze_direct(request_type, data, custom_query)
    
    def _decide_framework(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> str:
        """
        Decide qual framework usar baseado no tipo de tarefa e dados
        
        Returns:
            'crewai', 'langchain', 'direct', ou 'parallel'
        """
        request_type = request_type.lower()
        
        # Verifica regras explícitas
        if request_type in self.framework_rules:
            return self.framework_rules[request_type]
        
        # Análise heurística baseada em características
        data_size = self._estimate_data_size(data)
        complexity = self._estimate_complexity(request_type, custom_query)
        
        # CrewAI para tarefas complexas com múltiplos aspectos
        if complexity == 'high' and data_size == 'large':
            if self.crew_analyzer and self.crew_analyzer.is_available():
                return 'crewai'
        
        # LangChain para tarefas que precisam de memória ou RAG
        if 'documento' in request_type or 'memoria' in request_type or 'rag' in request_type:
            return 'langchain'
        
        # Paralelo para múltiplas análises independentes
        if 'multi' in request_type or 'batch' in request_type:
            return 'parallel'
        
        # Padrão: análise direta
        return 'direct'
    
    def _estimate_data_size(self, data: Dict) -> str:
        """Estima tamanho dos dados"""
        transport_results = data.get('transport_results', {}).get('results', [])
        vehicles_results = data.get('vehicles_results', {}).get('results', [])
        
        total_items = len(transport_results) + len(vehicles_results)
        
        if total_items > 100:
            return 'large'
        elif total_items > 20:
            return 'medium'
        else:
            return 'small'
    
    def _estimate_complexity(self, request_type: str, custom_query: Optional[str] = None) -> str:
        """Estima complexidade da tarefa"""
        complex_keywords = ['completa', 'estrategia', 'plano', 'otimizacao', 'multi', 'complexa']
        simple_keywords = ['custo', 'distancia', 'veiculo', 'rota', 'comparacao']
        
        request_lower = request_type.lower()
        
        if any(kw in request_lower for kw in complex_keywords):
            return 'high'
        elif any(kw in request_lower for kw in simple_keywords):
            return 'low'
        elif custom_query and len(custom_query) > 100:
            return 'high'
        else:
            return 'medium'
    
    def _analyze_with_crewai(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Executa análise usando CrewAI"""
        if not self.crew_analyzer or not self.crew_analyzer.is_available():
            logger.warning("CrewAI não disponível, usando análise direta")
            return self._analyze_direct(request_type, data, custom_query)
        
        result = self.crew_analyzer.analyze(request_type, data, custom_query)
        result['framework_used'] = 'crewai'
        result['framework_reason'] = 'Tarefa complexa que se beneficia de múltiplos agentes especializados'
        return result
    
    def _analyze_with_langchain(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Executa análise usando LangChain"""
        try:
            from langchain.chains import LLMChain
            from langchain.prompts import PromptTemplate
            from langchain_openai import ChatOpenAI
            from langchain_anthropic import ChatAnthropic
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            # Cria LLM baseado no provider configurado
            llm = self._create_langchain_llm()
            
            # Cria prompt template
            prompt = PromptTemplate(
                input_variables=["data", "query"],
                template="""Você é um especialista em logística e transporte rodoviário.
                
Dados fornecidos:
{data}

Tarefa: {query}

Analise os dados e forneça insights práticos, recomendações e benchmarks.
Responda em JSON com estrutura: {{"insights": [], "recomendacoes": [], "benchmarks": {{}}}}
"""
            )
            
            # Cria chain
            chain = LLMChain(llm=llm, prompt=prompt)
            
            # Executa
            data_str = json.dumps(data, indent=2, ensure_ascii=False, default=str)
            query = custom_query or f"Analise os dados de {request_type}"
            
            response = chain.run(data=data_str, query=query)
            
            # Tenta parsear JSON da resposta
            try:
                result_data = json.loads(response)
            except:
                result_data = {"raw_response": response}
            
            return {
                'success': True,
                'framework_used': 'langchain',
                'framework_reason': 'Tarefa que se beneficia de chains e processamento estruturado',
                'result': result_data,
                'request_type': request_type
            }
            
        except ImportError:
            logger.warning("LangChain não disponível, usando análise direta")
            return self._analyze_direct(request_type, data, custom_query)
        except Exception as e:
            logger.error(f"Erro na análise LangChain: {e}")
            return {
                'success': False,
                'framework_used': 'langchain',
                'error': str(e),
                'fallback': 'Tentando análise direta...'
            }
    
    def _create_langchain_llm(self):
        """Cria instância LLM para LangChain"""
        from config import settings
        
        provider = settings.AI_PROVIDER or 'openai'
        
        try:
            if provider == 'openai' and settings.OPENAI_API_KEY:
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(
                    model=settings.OPENAI_MODEL,
                    api_key=settings.OPENAI_API_KEY,
                    temperature=0.7
                )
            elif provider == 'anthropic' and settings.ANTHROPIC_API_KEY:
                from langchain_anthropic import ChatAnthropic
                return ChatAnthropic(
                    model=settings.ANTHROPIC_MODEL,
                    api_key=settings.ANTHROPIC_API_KEY,
                    temperature=0.7
                )
            elif provider == 'gemini' and settings.GEMINI_API_KEY:
                from langchain_google_genai import ChatGoogleGenerativeAI
                return ChatGoogleGenerativeAI(
                    model=settings.GEMINI_MODEL,
                    google_api_key=settings.GEMINI_API_KEY,
                    temperature=0.7
                )
            else:
                # Fallback
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(model='gpt-4o', temperature=0.7)
        except Exception as e:
            logger.error(f"Erro ao criar LLM LangChain: {e}")
            raise
    
    def _analyze_direct(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Executa análise direta (sem framework complexo)"""
        result = self.benchmark_analyzer.analyze(request_type, data, custom_query)
        result['framework_used'] = 'direct'
        result['framework_reason'] = 'Tarefa simples que não requer frameworks complexos'
        return result
    
    def _analyze_parallel(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Executa múltiplas análises em paralelo"""
        # Define quais análises fazer em paralelo
        parallel_analyses = ['custo', 'distancia', 'veiculo', 'rota']
        
        results = {}
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {}
            
            for analysis_type in parallel_analyses:
                # Decide framework para cada análise
                framework = self._decide_framework(analysis_type, data)
                
                if framework == 'direct':
                    future = executor.submit(self._analyze_direct, analysis_type, data)
                elif framework == 'crewai' and self.crew_analyzer and self.crew_analyzer.is_available():
                    future = executor.submit(self._analyze_with_crewai, analysis_type, data)
                else:
                    future = executor.submit(self._analyze_direct, analysis_type, data)
                
                futures[future] = analysis_type
            
            # Coleta resultados
            for future in as_completed(futures):
                analysis_type = futures[future]
                try:
                    results[analysis_type] = future.result()
                except Exception as e:
                    logger.error(f"Erro na análise paralela {analysis_type}: {e}")
                    results[analysis_type] = {
                        'success': False,
                        'error': str(e)
                    }
        
        # Consolida resultados
        return {
            'success': True,
            'framework_used': 'parallel',
            'framework_reason': 'Múltiplas análises executadas em paralelo para melhor performance',
            'parallel_results': results,
            'total_analyses': len(results),
            'successful_analyses': sum(1 for r in results.values() if r.get('success', False))
        }
    
    def compare_frameworks(
        self,
        request_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executa análise com múltiplos frameworks e compara resultados
        Útil para benchmarking de frameworks
        """
        import time
        
        results = {}
        timings = {}
        
        # Testa cada framework disponível
        frameworks_to_test = []
        
        if self.crew_analyzer and self.crew_analyzer.is_available():
            frameworks_to_test.append('crewai')
        
        try:
            from langchain.chains import LLMChain
            frameworks_to_test.append('langchain')
        except:
            pass
        
        frameworks_to_test.append('direct')
        
        for framework in frameworks_to_test:
            start_time = time.time()
            try:
                result = self.analyze(request_type, data, custom_query, force_framework=framework)
                elapsed = time.time() - start_time
                
                results[framework] = result
                timings[framework] = elapsed
            except Exception as e:
                logger.error(f"Erro ao testar framework {framework}: {e}")
                results[framework] = {'success': False, 'error': str(e)}
                timings[framework] = time.time() - start_time
        
        # Determina melhor framework baseado em tempo e qualidade
        best_framework = min(
            [f for f in frameworks_to_test if results.get(f, {}).get('success')],
            key=lambda f: timings.get(f, float('inf')),
            default='direct'
        )
        
        return {
            'success': True,
            'comparison': {
                'frameworks_tested': frameworks_to_test,
                'results': results,
                'timings': timings,
                'best_framework': best_framework,
                'recommendation': f"Para '{request_type}', recomendamos usar {best_framework}"
            }
        }
