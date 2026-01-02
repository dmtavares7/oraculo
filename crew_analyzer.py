#!/usr/bin/env python3
"""
Sistema Multi-Agente com CrewAI
Cria agentes especializados para análise de logística e transporte
"""

from typing import Dict, List, Optional, Any
from loguru import logger
import json

try:
    from crewai import Agent, Task, Crew, Process
    from crewai.tools import tool
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False
    # Criar stub para Task quando CrewAI não está disponível
    Task = None
    Agent = None
    Crew = None
    Process = None
    logger.warning("CrewAI não instalado. Instale com: pip install crewai")


if CREWAI_AVAILABLE:
    @tool
    def calcular_custo_rota(origem: str, destino: str, distancia_km: float, tipo_veiculo: str) -> str:
        """Calcula o custo de uma rota específica"""
        # Esta função será chamada pelos agentes
        return f"Custo estimado para rota {origem} -> {destino}: R$ {distancia_km * 2.5:.2f}"
    
    @tool
    def analisar_benchmark_custo(dados: str) -> str:
        """Analisa benchmarks de custo dos dados fornecidos"""
        try:
            dados_dict = json.loads(dados) if isinstance(dados, str) else dados
            custos = dados_dict.get('custos', [])
            if custos:
                media = sum(custos) / len(custos)
                return f"Custo médio: R$ {media:.2f}, Total: R$ {sum(custos):.2f}"
            return "Nenhum dado de custo disponível"
        except:
            return "Erro ao analisar dados de custo"
    
    @tool
    def comparar_veiculos(dados: str) -> str:
        """Compara diferentes tipos de veículos"""
        try:
            dados_dict = json.loads(dados) if isinstance(dados, str) else dados
            veiculos = dados_dict.get('veiculos', {})
            if veiculos:
                melhor = min(veiculos.items(), key=lambda x: x[1].get('custo_medio', float('inf')))
                return f"Melhor veículo: {melhor[0]} com custo médio de R$ {melhor[1].get('custo_medio', 0):.2f}"
            return "Nenhum dado de veículo disponível"
        except:
            return "Erro ao comparar veículos"


class CrewAnalyzer:
    """Sistema multi-agente usando CrewAI para análise de logística"""
    
    def __init__(self, llm_config: Optional[Dict] = None):
        """
        Inicializa o sistema CrewAI
        
        Args:
            llm_config: Configuração do LLM (provider, model, api_key)
        """
        if not CREWAI_AVAILABLE:
            raise ImportError("CrewAI não está instalado. Instale com: pip install crewai")
        
        self.llm_config = llm_config or {}
        self.agents = {}
        self.crew = None
        self.llm = self._create_llm()
        
        # Cria agentes especializados
        self._create_agents()
        logger.info("CrewAI Analyzer inicializado com agentes especializados")
    
    def _create_llm(self):
        """Cria instância LLM para CrewAI"""
        provider = self.llm_config.get('provider', 'openai')
        
        try:
            if provider == 'openai':
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(
                    model=self.llm_config.get('model', 'gpt-4o'),
                    api_key=self.llm_config.get('api_key'),
                    temperature=0.7
                )
            elif provider == 'anthropic':
                from langchain_anthropic import ChatAnthropic
                return ChatAnthropic(
                    model=self.llm_config.get('model', 'claude-3-5-sonnet-20241022'),
                    api_key=self.llm_config.get('api_key'),
                    temperature=0.7
                )
            elif provider == 'gemini':
                from langchain_google_genai import ChatGoogleGenerativeAI
                return ChatGoogleGenerativeAI(
                    model=self.llm_config.get('model', 'gemini-pro'),
                    google_api_key=self.llm_config.get('api_key'),
                    temperature=0.7
                )
            else:
                # Fallback para OpenAI
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(model='gpt-4o', temperature=0.7)
        except ImportError as e:
            logger.warning(f"Erro ao criar LLM: {e}. Usando padrão.")
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model='gpt-4o', temperature=0.7)
    
    def _create_agents(self):
        """Cria agentes especializados"""
        
        # Agente Analista de Custos
        self.agents['cost_analyst'] = Agent(
            role='Analista de Custos de Transporte',
            goal='Analisar e otimizar custos de transporte rodoviário',
            backstory="""Você é um especialista em análise de custos de transporte rodoviário.
            Tem anos de experiência em identificar oportunidades de economia e otimização.
            Você conhece profundamente a tabela ANTT e sabe como calcular custos precisos.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[calcular_custo_rota, analisar_benchmark_custo] if CREWAI_AVAILABLE else []
        )
        
        # Agente Especialista em Rotas
        self.agents['route_optimizer'] = Agent(
            role='Especialista em Otimização de Rotas',
            goal='Otimizar rotas e identificar padrões de transporte',
            backstory="""Você é um especialista em logística e otimização de rotas.
            Você analisa padrões de origem e destino, identifica rotas mais eficientes
            e sugere melhorias na distribuição de carga.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm
        )
        
        # Agente Analista de Frota
        self.agents['fleet_analyst'] = Agent(
            role='Analista de Frota de Veículos',
            goal='Analisar e recomendar otimizações na frota de veículos',
            backstory="""Você é um especialista em gestão de frotas.
            Você analisa valores FIPE, depreciação, utilização de veículos
            e recomenda quando renovar ou otimizar a frota.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[comparar_veiculos] if CREWAI_AVAILABLE else []
        )
        
        # Agente Estrategista
        self.agents['strategist'] = Agent(
            role='Estrategista de Logística',
            goal='Criar estratégias e recomendações de alto nível',
            backstory="""Você é um estrategista sênior em logística e transporte.
            Você analisa dados de múltiplas fontes, identifica tendências,
            e cria recomendações estratégicas para melhorar operações.""",
            verbose=True,
            allow_delegation=True,
            llm=self.llm
        )
    
    def analyze_with_crew(
        self,
        analysis_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executa análise usando crew de agentes
        
        Args:
            analysis_type: Tipo de análise ('custo', 'rota', 'frota', 'estrategia', 'completa')
            data: Dados para análise
            custom_query: Query customizada
        
        Returns:
            Dict com resultados da análise
        """
        if not CREWAI_AVAILABLE:
            return {
                'success': False,
                'error': 'CrewAI não está disponível'
            }
        
        try:
            # Prepara dados para os agentes
            data_str = json.dumps(data, indent=2, ensure_ascii=False, default=str)
            
            # Cria tarefas baseadas no tipo de análise
            tasks = self._create_tasks(analysis_type, data_str, custom_query)
            
            # Seleciona agentes baseado no tipo
            selected_agents = self._select_agents(analysis_type)
            
            # Cria crew
            self.crew = Crew(
                agents=selected_agents,
                tasks=tasks,
                process=Process.sequential,  # Executa sequencialmente
                verbose=True
            )
            
            # Executa análise
            logger.info(f"Executando análise CrewAI: {analysis_type}")
            result = self.crew.kickoff()
            
            return {
                'success': True,
                'analysis_type': analysis_type,
                'result': str(result),
                'agents_used': [agent.role for agent in selected_agents]
            }
            
        except Exception as e:
            logger.error(f"Erro na análise CrewAI: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_tasks(
        self,
        analysis_type: str,
        data_str: str,
        custom_query: Optional[str] = None
    ) -> List:
        """Cria tarefas para os agentes"""
        tasks = []
        
        if analysis_type == 'custo' or analysis_type == 'completa':
            tasks.append(Task(
                description=f"""Analise os dados de custo fornecidos e identifique:
                1. Custos totais e médios
                2. Oportunidades de economia
                3. Comparação entre tipos de veículos
                4. Recomendações práticas para redução de custos
                
                Dados: {data_str}
                """,
                agent=self.agents['cost_analyst'],
                expected_output="Análise detalhada de custos com recomendações específicas"
            ))
        
        if analysis_type == 'rota' or analysis_type == 'completa':
            tasks.append(Task(
                description=f"""Analise os dados de rotas e identifique:
                1. Padrões de origem e destino
                2. Rotas mais utilizadas
                3. Oportunidades de consolidação
                4. Otimizações de roteamento
                
                Dados: {data_str}
                """,
                agent=self.agents['route_optimizer'],
                expected_output="Análise de rotas com recomendações de otimização"
            ))
        
        if analysis_type == 'frota' or analysis_type == 'completa':
            tasks.append(Task(
                description=f"""Analise a frota de veículos e forneça:
                1. Avaliação do valor total da frota
                2. Análise de utilização
                3. Recomendações de renovação
                4. Otimização da composição da frota
                
                Dados: {data_str}
                """,
                agent=self.agents['fleet_analyst'],
                expected_output="Análise de frota com recomendações estratégicas"
            ))
        
        if analysis_type == 'estrategia' or analysis_type == 'completa':
            tasks.append(Task(
                description=f"""Com base em todas as análises anteriores, crie:
                1. Estratégia consolidada de otimização
                2. Priorização de ações
                3. Impacto estimado de cada recomendação
                4. Plano de ação executável
                
                {f'Query específica: {custom_query}' if custom_query else ''}
                """,
                agent=self.agents['strategist'],
                expected_output="Estratégia completa com plano de ação"
            ))
        
        if analysis_type == 'custom' and custom_query:
            tasks.append(Task(
                description=f"""{custom_query}
                
                Dados disponíveis: {data_str}
                """,
                agent=self.agents['strategist'],
                expected_output="Resposta detalhada à query customizada"
            ))
        
        return tasks
    
    def _select_agents(self, analysis_type: str) -> List[Agent]:
        """Seleciona agentes baseado no tipo de análise"""
        agent_map = {
            'custo': [self.agents['cost_analyst'], self.agents['strategist']],
            'rota': [self.agents['route_optimizer'], self.agents['strategist']],
            'frota': [self.agents['fleet_analyst'], self.agents['strategist']],
            'estrategia': [self.agents['strategist']],
            'completa': [
                self.agents['cost_analyst'],
                self.agents['route_optimizer'],
                self.agents['fleet_analyst'],
                self.agents['strategist']
            ],
            'custom': [self.agents['strategist']]
        }
        
        return agent_map.get(analysis_type, [self.agents['strategist']])


class CrewAnalyzerWrapper:
    """Wrapper para usar CrewAI de forma opcional"""
    
    def __init__(self, llm_config: Optional[Dict] = None):
        self.crew_analyzer = None
        self.llm_config = llm_config
        
        if CREWAI_AVAILABLE:
            try:
                self.crew_analyzer = CrewAnalyzer(llm_config=llm_config)
            except Exception as e:
                logger.warning(f"Erro ao inicializar CrewAI: {e}")
    
    def is_available(self) -> bool:
        """Verifica se CrewAI está disponível"""
        return self.crew_analyzer is not None
    
    def analyze(
        self,
        analysis_type: str,
        data: Dict[str, Any],
        custom_query: Optional[str] = None
    ) -> Dict[str, Any]:
        """Executa análise com CrewAI"""
        if not self.is_available():
            return {
                'success': False,
                'error': 'CrewAI não está disponível. Instale com: pip install crewai'
            }
        
        return self.crew_analyzer.analyze_with_crew(analysis_type, data, custom_query)
