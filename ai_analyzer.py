#!/usr/bin/env python3
"""
Módulo de Análise com IA
Suporta múltiplos provedores: OpenAI (GPT-5.2), Anthropic (Claude Opus 4.5/Sonnet 4.5), Google (Gemini 3), Ollama
"""

from typing import Dict, List, Optional, Any
from loguru import logger
from abc import ABC, abstractmethod
import json


class AIProvider(ABC):
    """Interface abstrata para provedores de IA"""
    
    @abstractmethod
    def analyze(self, prompt: str, context: Optional[Dict] = None) -> Dict:
        """Analisa dados e retorna insights"""
        pass


class OpenAIProvider(AIProvider):
    """Provedor OpenAI (GPT-5.2, GPT-4o, GPT-4)"""
    
    def __init__(self, api_key: str, model: str = "gpt-5.2"):
        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=api_key)
            self.model = model
            logger.info(f"OpenAI Provider inicializado com modelo {model}")
        except ImportError:
            raise ImportError("Instale openai: pip install openai")
    
    def analyze(self, prompt: str, context: Optional[Dict] = None) -> Dict:
        """Analisa usando OpenAI"""
        try:
            messages = [
                {"role": "system", "content": self._get_system_prompt()},
                {"role": "user", "content": self._build_prompt(prompt, context)}
            ]
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            result = json.loads(content)
            
            return {
                'success': True,
                'provider': 'openai',
                'model': self.model,
                'result': result
            }
        except Exception as e:
            logger.error(f"Erro ao analisar com OpenAI: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_system_prompt(self) -> str:
        return """Você é um especialista em logística e transporte rodoviário.
Analise os dados fornecidos e forneça insights práticos, recomendações e benchmarks.
Responda sempre em JSON com estrutura: {"insights": [], "recomendacoes": [], "benchmarks": {}}"""
    
    def _build_prompt(self, prompt: str, context: Optional[Dict]) -> str:
        if context:
            context_str = json.dumps(context, indent=2, ensure_ascii=False)
            return f"{prompt}\n\nContexto:\n{context_str}"
        return prompt


class AnthropicProvider(AIProvider):
    """Provedor Anthropic (Claude Opus 4.5, Sonnet 4.5)"""
    
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=api_key)
            self.model = model
            logger.info(f"Anthropic Provider inicializado com modelo {model}")
        except ImportError:
            raise ImportError("Instale anthropic: pip install anthropic")
    
    def analyze(self, prompt: str, context: Optional[Dict] = None) -> Dict:
        """Analisa usando Anthropic Claude"""
        try:
            system_prompt = self._get_system_prompt()
            user_prompt = self._build_prompt(prompt, context)
            
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            content = message.content[0].text
            result = json.loads(content)
            
            return {
                'success': True,
                'provider': 'anthropic',
                'model': self.model,
                'result': result
            }
        except Exception as e:
            logger.error(f"Erro ao analisar com Anthropic: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_system_prompt(self) -> str:
        return """Você é um especialista em logística e transporte rodoviário.
Analise os dados fornecidos e forneça insights práticos, recomendações e benchmarks.
Responda sempre em JSON com estrutura: {"insights": [], "recomendacoes": [], "benchmarks": {}}"""
    
    def _build_prompt(self, prompt: str, context: Optional[Dict]) -> str:
        if context:
            context_str = json.dumps(context, indent=2, ensure_ascii=False)
            return f"{prompt}\n\nContexto:\n{context_str}"
        return prompt


class OllamaProvider(AIProvider):
    """Provedor Ollama (modelos locais)"""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2"):
        self.base_url = base_url.rstrip('/')
        self.model = model
        logger.info(f"Ollama Provider inicializado com modelo {model}")
    
    def analyze(self, prompt: str, context: Optional[Dict] = None) -> Dict:
        """Analisa usando Ollama"""
        try:
            import requests
            
            system_prompt = self._get_system_prompt()
            user_prompt = self._build_prompt(prompt, context)
            
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "format": "json"
                },
                timeout=120
            )
            response.raise_for_status()
            
            result_text = response.json().get('response', '{}')
            result = json.loads(result_text)
            
            return {
                'success': True,
                'provider': 'ollama',
                'model': self.model,
                'result': result
            }
        except Exception as e:
            logger.error(f"Erro ao analisar com Ollama: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_system_prompt(self) -> str:
        return """Você é um especialista em logística e transporte rodoviário.
Analise os dados fornecidos e forneça insights práticos, recomendações e benchmarks.
Responda sempre em JSON com estrutura: {"insights": [], "recomendacoes": [], "benchmarks": {}}"""
    
    def _build_prompt(self, prompt: str, context: Optional[Dict]) -> str:
        if context:
            context_str = json.dumps(context, indent=2, ensure_ascii=False)
            return f"{prompt}\n\nContexto:\n{context_str}"
        return prompt


class GeminiProvider(AIProvider):
    """Provedor Google Gemini (Gemini 3.0)"""
    
    def __init__(self, api_key: str, model: str = "gemini-3.0-pro"):
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self.client = genai
            self.model_name = model
            self.model = genai.GenerativeModel(model)
            logger.info(f"Gemini Provider inicializado com modelo {model}")
        except ImportError:
            raise ImportError("Instale google-generativeai: pip install google-generativeai")
    
    def analyze(self, prompt: str, context: Optional[Dict] = None) -> Dict:
        """Analisa usando Google Gemini"""
        try:
            system_prompt = self._get_system_prompt()
            user_prompt = self._build_prompt(prompt, context)
            
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            
            # Gemini usa generate_content
            response = self.model.generate_content(
                full_prompt,
                generation_config={
                    "temperature": 0.7,
                    "response_mime_type": "application/json"
                }
            )
            
            content = response.text
            result = json.loads(content)
            
            return {
                'success': True,
                'provider': 'gemini',
                'model': self.model_name,
                'result': result
            }
        except Exception as e:
            logger.error(f"Erro ao analisar com Gemini: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_system_prompt(self) -> str:
        return """Você é um especialista em logística e transporte rodoviário.
Analise os dados fornecidos e forneça insights práticos, recomendações e benchmarks.
Responda sempre em JSON com estrutura: {"insights": [], "recomendacoes": [], "benchmarks": {}}"""
    
    def _build_prompt(self, prompt: str, context: Optional[Dict]) -> str:
        if context:
            context_str = json.dumps(context, indent=2, ensure_ascii=False)
            return f"{prompt}\n\nContexto:\n{context_str}"
        return prompt


class AIAnalyzer:
    """Analisador de IA que suporta múltiplos provedores"""
    
    def __init__(self, provider: Optional[str] = None, **kwargs):
        """
        Inicializa analisador de IA
        
        Args:
            provider: 'openai', 'anthropic', 'gemini', 'ollama' ou None (auto-detect)
            **kwargs: Configurações específicas do provedor
        """
        self.provider_instance = None
        
        if provider == 'openai' or (provider is None and kwargs.get('openai_api_key')):
            self.provider_instance = OpenAIProvider(
                api_key=kwargs.get('openai_api_key', ''),
                model=kwargs.get('openai_model', 'gpt-5.2')
            )
        elif provider == 'anthropic' or (provider is None and kwargs.get('anthropic_api_key')):
            self.provider_instance = AnthropicProvider(
                api_key=kwargs.get('anthropic_api_key', ''),
                model=kwargs.get('anthropic_model', 'claude-3-5-sonnet-20241022')
            )
        elif provider == 'gemini' or (provider is None and kwargs.get('gemini_api_key')):
            self.provider_instance = GeminiProvider(
                api_key=kwargs.get('gemini_api_key', ''),
                model=kwargs.get('gemini_model', 'gemini-3.0-pro')
            )
        elif provider == 'ollama' or (provider is None and kwargs.get('ollama_base_url')):
            self.provider_instance = OllamaProvider(
                base_url=kwargs.get('ollama_base_url', 'http://localhost:11434'),
                model=kwargs.get('ollama_model', 'llama3.2')
            )
        else:
            logger.warning("Nenhum provedor de IA configurado")
    
    def analyze_transport_data(self, transport_results: List[Dict]) -> Dict:
        """Analisa dados de transporte com IA"""
        if not self.provider_instance:
            return {'success': False, 'error': 'Provedor de IA não configurado'}
        
        prompt = """Analise os dados de transporte fornecidos e identifique:
1. Padrões de custo e distância
2. Oportunidades de otimização
3. Comparações entre tipos de veículos
4. Recomendações práticas para redução de custos
5. Benchmarks do setor"""
        
        context = {
            'total_rotas': len(transport_results),
            'rotas': transport_results[:10]  # Limita para não exceder tokens
        }
        
        return self.provider_instance.analyze(prompt, context)
    
    def generate_recommendations(self, benchmarks: Dict) -> Dict:
        """Gera recomendações inteligentes baseadas em benchmarks"""
        if not self.provider_instance:
            return {'success': False, 'error': 'Provedor de IA não configurado'}
        
        prompt = """Com base nos benchmarks fornecidos, gere recomendações práticas e acionáveis para:
1. Redução de custos operacionais
2. Otimização de rotas
3. Seleção de veículos
4. Gestão de carga
5. Melhorias de eficiência"""
        
        return self.provider_instance.analyze(prompt, benchmarks)
    
    def analyze_vehicle_fleet(self, vehicles_data: List[Dict]) -> Dict:
        """Analisa frota de veículos com IA"""
        if not self.provider_instance:
            return {'success': False, 'error': 'Provedor de IA não configurado'}
        
        prompt = """Analise a frota de veículos e forneça:
1. Avaliação do valor total da frota
2. Recomendações de renovação
3. Análise de depreciação
4. Sugestões de otimização da frota"""
        
        context = {'veiculos': vehicles_data}
        
        return self.provider_instance.analyze(prompt, context)
    
    def compare_scenarios(self, scenario1: Dict, scenario2: Dict) -> Dict:
        """Compara dois cenários de transporte"""
        if not self.provider_instance:
            return {'success': False, 'error': 'Provedor de IA não configurado'}
        
        prompt = """Compare os dois cenários de transporte fornecidos e identifique:
1. Diferenças de custo e eficiência
2. Vantagens e desvantagens de cada cenário
3. Recomendação de qual cenário escolher
4. Justificativa baseada em dados"""
        
        context = {
            'cenario_1': scenario1,
            'cenario_2': scenario2
        }
        
        return self.provider_instance.analyze(prompt, context)
