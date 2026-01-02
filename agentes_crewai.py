#!/usr/bin/env python3
"""
Agentes CrewAI Especializados em Cálculos
Integra agentes de cálculo com CrewAI para orquestração inteligente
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
    Agent = None
    Task = None
    Crew = None
    Process = None
    logger.warning("CrewAI não instalado. Instale com: pip install crewai")

from agentes_calculo import (
    OrquestradorAgentesCalculo,
    AgenteCalculoDeterministico,
    AgenteCalculoHeuristico,
    AgenteCalculoAlgebrico,
    AgenteCalculoEstatistico
)


if CREWAI_AVAILABLE:
    # Tools para os agentes CrewAI
    @tool
    def calcular_custo_deterministico(origem: str, destino: str, distancia_km: float, tipo_veiculo: str) -> str:
        """Calcula custo operacional usando método determinístico (fórmulas exatas)"""
        try:
            orquestrador = OrquestradorAgentesCalculo()
            resultado = orquestrador.agente_deterministico.calcular(
                "custo_operacional",
                {
                    "distancia_km": distancia_km,
                    "tipo_veiculo": tipo_veiculo,
                    "tem_retorno_garantido": False
                }
            )
            return json.dumps({
                "valor": resultado.valor,
                "confianca": resultado.confianca,
                "explicacao": resultado.explicacao
            }, ensure_ascii=False)
        except Exception as e:
            return f"Erro: {str(e)}"
    
    @tool
    def calcular_estimativa_heuristica(distancia_km: float, tipo_veiculo: str) -> str:
        """Calcula estimativa rápida usando regras heurísticas (experiência)"""
        try:
            orquestrador = OrquestradorAgentesCalculo()
            resultado = orquestrador.agente_heuristico.calcular(
                "estimativa_custo_rapida",
                {
                    "distancia_km": distancia_km,
                    "tipo_veiculo": tipo_veiculo
                }
            )
            return json.dumps({
                "valor": resultado.valor,
                "confianca": resultado.confianca,
                "explicacao": resultado.explicacao
            }, ensure_ascii=False)
        except Exception as e:
            return f"Erro: {str(e)}"
    
    @tool
    def otimizar_preco_algebrico(custo: float, piso_antt: float, margem_minima: float = 15, margem_ideal: float = 25) -> str:
        """Otimiza preço usando cálculos algébricos"""
        try:
            orquestrador = OrquestradorAgentesCalculo()
            resultado = orquestrador.agente_algebrico.calcular(
                "otimizar_preco",
                {
                    "custo": custo,
                    "piso_antt": piso_antt,
                    "margem_minima": margem_minima,
                    "margem_ideal": margem_ideal
                }
            )
            return json.dumps({
                "valores": resultado.valor,
                "confianca": resultado.confianca,
                "explicacao": resultado.explicacao
            }, ensure_ascii=False)
        except Exception as e:
            return f"Erro: {str(e)}"
    
    @tool
    def analisar_estatisticamente(custos: str) -> str:
        """Analisa dados estatisticamente (média, desvio padrão, tendências)"""
        try:
            custos_list = json.loads(custos) if isinstance(custos, str) else custos
            orquestrador = OrquestradorAgentesCalculo()
            resultado = orquestrador.agente_estatistico.calcular(
                "analise_estatistica_custos",
                {"custos": custos_list}
            )
            return json.dumps({
                "estatisticas": resultado.valor,
                "confianca": resultado.confianca,
                "explicacao": resultado.explicacao
            }, ensure_ascii=False)
        except Exception as e:
            return f"Erro: {str(e)}"


class CrewAICalculoOrchestrator:
    """
    Orquestra agentes CrewAI especializados em diferentes tipos de cálculos
    """
    
    def __init__(self, llm_config: Optional[Dict] = None):
        if not CREWAI_AVAILABLE:
            raise ImportError("CrewAI não está instalado. Instale com: pip install crewai")
        
        self.llm_config = llm_config or {}
        self.llm = self._create_llm()
        self.orquestrador_calculo = OrquestradorAgentesCalculo()
        
        # Cria agentes especializados
        self.agents = self._create_agents()
        logger.info("CrewAI Calculo Orchestrator inicializado")
    
    def _create_llm(self):
        """Cria instância LLM para CrewAI"""
        from config import settings
        
        provider = self.llm_config.get('provider') or settings.AI_PROVIDER or 'openai'
        
        try:
            if provider == 'openai':
                from langchain_openai import ChatOpenAI
                api_key = self.llm_config.get('api_key') or settings.OPENAI_API_KEY
                model = self.llm_config.get('model') or settings.OPENAI_MODEL
                return ChatOpenAI(model=model, api_key=api_key, temperature=0.3)
            
            elif provider == 'anthropic':
                from langchain_anthropic import ChatAnthropic
                api_key = self.llm_config.get('api_key') or settings.ANTHROPIC_API_KEY
                model = self.llm_config.get('model') or settings.ANTHROPIC_MODEL
                return ChatAnthropic(model=model, api_key=api_key, temperature=0.3)
            
            elif provider == 'gemini':
                from langchain_google_genai import ChatGoogleGenerativeAI
                api_key = self.llm_config.get('api_key') or settings.GEMINI_API_KEY
                model = self.llm_config.get('model') or settings.GEMINI_MODEL
                return ChatGoogleGenerativeAI(model=model, google_api_key=api_key, temperature=0.3)
            
            else:
                # Fallback
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(model='gpt-4o', temperature=0.3)
        
        except Exception as e:
            logger.error(f"Erro ao criar LLM: {e}")
            raise
    
    def _create_agents(self) -> Dict[str, Agent]:
        """Cria agentes especializados em diferentes tipos de cálculos"""
        
        agents = {}
        
        # Agente Determinístico
        agents['deterministico'] = Agent(
            role='Especialista em Cálculos Determinísticos',
            goal='Executar cálculos exatos baseados em fórmulas matemáticas precisas',
            backstory="""Você é um matemático especializado em cálculos determinísticos.
            Você trabalha com fórmulas exatas, sem aproximações. Seus cálculos têm 100% de confiança.
            Você é responsável por cálculos de custo operacional, piso ANTT, margens de lucro.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[calcular_custo_deterministico] if CREWAI_AVAILABLE else []
        )
        
        # Agente Heurístico
        agents['heuristico'] = Agent(
            role='Especialista em Cálculos Heurísticos',
            goal='Fornecer estimativas rápidas baseadas em regras de experiência',
            backstory="""Você é um especialista com anos de experiência em logística.
            Você usa regras práticas e heurísticas para fornecer estimativas rápidas.
            Seus cálculos são aproximados mas úteis para decisões rápidas.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[calcular_estimativa_heuristica] if CREWAI_AVAILABLE else []
        )
        
        # Agente Algébrico
        agents['algebrico'] = Agent(
            role='Especialista em Cálculos Algébricos',
            goal='Resolver equações e otimizar valores usando álgebra',
            backstory="""Você é um especialista em álgebra e otimização.
            Você resolve equações complexas, encontra pontos de equilíbrio,
            e otimiza preços e custos usando métodos algébricos.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[otimizar_preco_algebrico] if CREWAI_AVAILABLE else []
        )
        
        # Agente Estatístico
        agents['estatistico'] = Agent(
            role='Especialista em Análise Estatística',
            goal='Analisar dados estatisticamente e identificar tendências',
            backstory="""Você é um estatístico especializado em análise de dados logísticos.
            Você calcula médias, desvios padrão, identifica tendências,
            e fornece análises probabilísticas baseadas em dados históricos.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[analisar_estatisticamente] if CREWAI_AVAILABLE else []
        )
        
        # Agente Coordenador
        agents['coordenador'] = Agent(
            role='Coordenador de Cálculos',
            goal='Orquestrar múltiplos agentes e gerar consenso',
            backstory="""Você é o coordenador que orquestra todos os especialistas.
            Você recebe resultados de diferentes agentes, analisa as diferenças,
            e gera uma recomendação final baseada em consenso e confiança.""",
            verbose=True,
            allow_delegation=True,
            llm=self.llm
        )
        
        return agents
    
    def analisar_frete_completo(
        self,
        origem: str,
        destino: str,
        distancia_km: float,
        tipo_veiculo: str,
        preco_oferecido: Optional[float] = None
    ) -> Dict:
        """
        Analisa frete usando todos os agentes especializados
        """
        # Cria tarefas para cada agente
        tasks = []
        
        # Tarefa 1: Cálculo Determinístico
        tasks.append(Task(
            description=f"""Calcule o custo operacional exato para a rota:
            Origem: {origem}
            Destino: {destino}
            Distância: {distancia_km} km
            Tipo de veículo: {tipo_veiculo}
            
            Use cálculos determinísticos (fórmulas exatas) com 100% de confiança.""",
            agent=self.agents['deterministico'],
            expected_output="Custo operacional exato em formato JSON com breakdown detalhado"
        ))
        
        # Tarefa 2: Estimativa Heurística
        tasks.append(Task(
            description=f"""Forneça uma estimativa rápida usando regras heurísticas:
            Distância: {distancia_km} km
            Tipo de veículo: {tipo_veiculo}
            
            Use sua experiência para uma estimativa rápida.""",
            agent=self.agents['heuristico'],
            expected_output="Estimativa rápida em formato JSON com nível de confiança"
        ))
        
        # Tarefa 3: Otimização Algébrica (se preço fornecido)
        if preco_oferecido:
            tasks.append(Task(
                description=f"""Otimize o preço usando cálculos algébricos:
                Preço oferecido: R$ {preco_oferecido}
                
                Calcule preço mínimo, ideal e premium baseado em margens.""",
                agent=self.agents['algebrico'],
                expected_output="Preços otimizados em formato JSON"
            ))
        
        # Tarefa 4: Coordenação e Consenso
        tasks.append(Task(
            description=f"""Analise todos os resultados anteriores e gere uma recomendação final:
            1. Compare os resultados determinísticos e heurísticos
            2. Se houver preço oferecido, analise a viabilidade
            3. Gere uma decisão clara: ACEITAR, AVALIAR ou RECUSAR
            4. Justifique sua decisão baseada nos cálculos de todos os agentes
            
            Considere a confiança de cada método ao gerar o consenso.""",
            agent=self.agents['coordenador'],
            expected_output="Recomendação final em formato JSON com decisão, justificativa e consenso"
        ))
        
        # Cria crew e executa
        crew = Crew(
            agents=list(self.agents.values()),
            tasks=tasks,
            process=Process.sequential,
            verbose=True
        )
        
        try:
            resultado = crew.kickoff()
            
            return {
                'success': True,
                'resultado': str(resultado),
                'agentes_utilizados': ['deterministico', 'heuristico', 'algebrico', 'coordenador'],
                'metodo': 'crewai_multi_agente'
            }
        except Exception as e:
            logger.error(f"Erro na análise CrewAI: {e}")
            return {
                'success': False,
                'error': str(e)
            }

