#!/usr/bin/env python3
"""
Configurações do Orquestrador de Logística e Transporte
Centraliza todas as configurações do sistema
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configurações centralizadas do sistema"""
    
    # APIs
    GOOGLE_MAPS_API_KEY: Optional[str] = Field(default=None, description="Chave da API do Google Maps")
    ANTT_API_KEY: Optional[str] = Field(default=None, description="Chave da API da ANTT (se disponível)")
    FIPE_API_URL: str = Field(default="https://parallelum.com.br/fipe/api/v1", description="URL da API FIPE")
    
    # Banco de Dados
    DATABASE_URL: Optional[str] = Field(default=None, description="String de conexão PostgreSQL (formato: postgresql://user:pass@host:port/db)")
    
    # IA Providers
    AI_PROVIDER: Optional[str] = Field(default=None, description="Provedor de IA: openai, anthropic, gemini, ollama")
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="Chave da API OpenAI")
    OPENAI_MODEL: str = Field(default="gpt-5.2", description="Modelo OpenAI (gpt-5.2, gpt-4o, gpt-4o-mini)")
    ANTHROPIC_API_KEY: Optional[str] = Field(default=None, description="Chave da API Anthropic")
    ANTHROPIC_MODEL: str = Field(default="claude-3-5-sonnet-20241022", description="Modelo Anthropic (claude-3-5-opus-20241022, claude-3-5-sonnet-20241022)")
    GEMINI_API_KEY: Optional[str] = Field(default=None, description="Chave da API Google Gemini")
    GEMINI_MODEL: str = Field(default="gemini-3.0-pro", description="Modelo Gemini (gemini-3.0-pro, gemini-3.0-flash)")
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434", description="URL base do Ollama")
    OLLAMA_MODEL: str = Field(default="llama3.2", description="Modelo Ollama")
    ENABLE_AI_ANALYSIS: bool = Field(default=True, description="Habilitar análises com IA")
    
    # CrewAI (Multi-Agente)
    ENABLE_CREWAI: bool = Field(default=False, description="Habilitar sistema multi-agente CrewAI")
    CREWAI_LLM_PROVIDER: Optional[str] = Field(default=None, description="Provedor LLM para CrewAI: openai, anthropic, gemini")
    
    # Diretórios
    DATA_DIR: Path = Field(default=Path("data"), description="Diretório para planilhas de entrada")
    OUTPUT_DIR: Path = Field(default=Path("output"), description="Diretório para resultados")
    REPORTS_DIR: Path = Field(default=Path("reports"), description="Diretório para relatórios")
    CACHE_DIR: Path = Field(default=Path(".cache"), description="Diretório para cache")
    
    # Configurações de processamento
    MAX_WORKERS: int = Field(default=4, description="Número máximo de workers para processamento paralelo")
    REQUEST_TIMEOUT: int = Field(default=30, description="Timeout para requisições HTTP (segundos)")
    CACHE_TTL: int = Field(default=3600, description="TTL do cache em segundos")
    
    # Configurações de análise
    ENABLE_BENCHMARKS: bool = Field(default=True, description="Habilitar análise de benchmarks")
    ENABLE_VISUALIZATIONS: bool = Field(default=True, description="Habilitar geração de visualizações")
    
    # Logging
    LOG_LEVEL: str = Field(default="INFO", description="Nível de logging")
    LOG_FILE: Optional[Path] = Field(default=None, description="Arquivo de log (None = console apenas)")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Cria diretórios se não existirem
        self.DATA_DIR.mkdir(exist_ok=True)
        self.OUTPUT_DIR.mkdir(exist_ok=True)
        self.REPORTS_DIR.mkdir(exist_ok=True)
        self.CACHE_DIR.mkdir(exist_ok=True)
    
    def validate(self) -> tuple[bool, list[str]]:
        """Valida configurações e retorna (é_válido, lista_de_erros)"""
        errors = []
        
        if not self.GOOGLE_MAPS_API_KEY:
            errors.append("GOOGLE_MAPS_API_KEY não configurada")
        
        # Validação de IA (opcional)
        if self.ENABLE_AI_ANALYSIS:
            if self.AI_PROVIDER == 'openai' and not self.OPENAI_API_KEY:
                errors.append("OPENAI_API_KEY não configurada (AI_PROVIDER=openai)")
            elif self.AI_PROVIDER == 'anthropic' and not self.ANTHROPIC_API_KEY:
                errors.append("ANTHROPIC_API_KEY não configurada (AI_PROVIDER=anthropic)")
            elif self.AI_PROVIDER == 'gemini' and not self.GEMINI_API_KEY:
                errors.append("GEMINI_API_KEY não configurada (AI_PROVIDER=gemini)")
        
        if self.MAX_WORKERS < 1:
            errors.append("MAX_WORKERS deve ser maior que 0")
        
        if self.REQUEST_TIMEOUT < 1:
            errors.append("REQUEST_TIMEOUT deve ser maior que 0")
        
        return len(errors) == 0, errors


# Instância global
settings = Settings()
