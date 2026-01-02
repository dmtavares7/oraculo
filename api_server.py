#!/usr/bin/env python3
"""
API REST do Oráculo Logístico
Servidor FastAPI para integração com Open WebUI e outras interfaces

================================================================================
RESPONSABILIDADE E "DONO"
================================================================================
Este arquivo é o SERVIDOR API PRINCIPAL que expõe endpoints REST para:
- Open WebUI (via openwebui_tools.py)
- Outras interfaces (frontend, integrações, etc.)

DONO: Time de API
RESPONSABILIDADE: Endpoints REST, validação de dados, formatação de respostas
DEPENDÊNCIAS: 
  - core/* (lógica de negócio)
  - integrations/* (APIs externas)
  - agents/* (orquestradores)

IMPORTANTE:
- Este arquivo NÃO deve conter lógica de negócio complexa
- Deve apenas orquestrar chamadas aos módulos core/
- Validação de dados via Pydantic (api_models.py)

================================================================================
"""

from fastapi import FastAPI, HTTPException, Request, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from loguru import logger
import traceback
from typing import Dict, Any

from api_models import (
    FreteRequest,
    CustoRequest,
    PisoANTTRequest,
    BatchRequest,
    HealthResponse,
    CalculoRequest,
    ValidationError,
    HTTPValidationError,
    # Novos modelos para roteirização
    Parada,
    RoteirizacaoMultiplaRequest,
    RoteirizacaoMultiplaResponse,
    RoteiroRequest,
    RoteiroResponse,
    ParadaSequenciada,
    MatrizDistanciasRequest,
    PrecificacaoRotaRequest,
    PrecificacaoRotaResponse,
    CompararFrotaSpotRequest,
    CustoFrotaPropria,
    PrecificacaoSpot,
    ComparativoFrotaSpot,
    # Roteirização completa
    RoteirizacaoCompletaRequest,
    RoteirizacaoCompletaResponse
)
from analise_viabilidade import AnaliseViabilidade
from custo_operacional import CustoOperacionalCalculator
from antt_calculator import ANTTCalculator
from orchestrator import LogisticsOrchestrator
from roteirizador import RoteirizadorORTools
from geocoding import GeocodingService
from precificador import Precificador
from roteirizador_completo import RoteirizadorCompleto
from interpretador_tabela import InterpretadorTabela

# Inicializa FastAPI
app = FastAPI(
    title="Oraculo_Logistico_API",
    description="API para analise de viabilidade de frete rodoviario",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Sobrescreve schemas de erro do FastAPI para ter títulos válidos
from fastapi.openapi.utils import get_openapi
import re

def fix_titles_recursive(obj):
    """Corrige todos os títulos inválidos recursivamente"""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "title" and isinstance(value, str):
                # Remove espaços, acentos e caracteres especiais, mantém apenas alfanuméricos e underscores
                fixed = re.sub(r'[^a-zA-Z0-9_]', '_', value.lower())
                # Remove underscores múltiplos
                fixed = re.sub(r'_+', '_', fixed)
                # Remove underscores no início e fim
                fixed = fixed.strip('_')
                obj[key] = fixed
            else:
                fix_titles_recursive(value)
    elif isinstance(obj, list):
        for item in obj:
            fix_titles_recursive(item)

def fix_schema_names(obj, parent_key=None):
    """Corrige nomes de schemas (chaves) recursivamente"""
    if isinstance(obj, dict):
        new_dict = {}
        for key, value in obj.items():
            # Se estamos em components.schemas, corrige os nomes dos schemas
            if parent_key == "schemas" and isinstance(value, dict):
                # Corrige o nome do schema
                fixed_key = re.sub(r'[^a-zA-Z0-9_]', '_', key.lower())
                fixed_key = re.sub(r'_+', '_', fixed_key).strip('_')
                new_dict[fixed_key] = fix_schema_names(value, "schema")
            else:
                new_dict[key] = fix_schema_names(value, key)
        return new_dict
    elif isinstance(obj, list):
        return [fix_schema_names(item, parent_key) for item in obj]
    else:
        return obj

def snake_to_camel(s):
    """Converte para snake_case (apenas alfanuméricos e underscores) - Open WebUI requer isso"""
    if not s or not isinstance(s, str):
        return s
    # Remove caracteres inválidos e substitui espaços por underscore
    normalized = re.sub(r'[\s-]+', '_', s.strip())
    # Remove tudo que não é alfanumérico ou underscore
    cleaned = re.sub(r'[^a-zA-Z0-9_]', '', normalized)
    if not cleaned:
        return s
    
    # Separa por underscore primeiro
    parts = [p for p in cleaned.split('_') if p]
    
    # Se não tem underscore, tenta separar por transições de maiúscula/minúscula
    if len(parts) == 1:
        word = parts[0]
        # Detecta transições: minúscula->maiúscula ou múltiplas maiúsculas->minúscula
        new_parts = []
        current = ''
        for i, char in enumerate(word):
            if char.isupper():
                if current and current[-1].islower():
                    # Minúscula -> Maiúscula = nova palavra
                    new_parts.append(current.lower())
                    current = char
                elif current and i > 0 and word[i-1].isupper() and i < len(word)-1 and word[i+1].islower():
                    # Múltiplas maiúsculas -> minúscula = acrônimo terminou
                    new_parts.append(current.lower())
                    current = char
                else:
                    current += char
            else:
                current += char
        if current:
            new_parts.append(current.lower())
        if new_parts:
            parts = new_parts
    
    if not parts:
        return s.lower()
    
    # Converte tudo para minúscula e junta com underscore (snake_case)
    result = '_'.join(part.lower() for part in parts)
    return result

def fix_all_ids_recursive(obj, convert_to_camel=True):
    """Corrige todos os IDs recursivamente - remove underscores ou converte para camelCase"""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "operationId" and isinstance(value, str):
                # Converte operationId para camelCase SEM underscores
                obj[key] = snake_to_camel(value)
            elif key == "title" and isinstance(value, str):
                # Converte title para camelCase SEM underscores (Open WebUI usa como ID)
                obj[key] = snake_to_camel(value)
            elif key == "tags" and isinstance(value, list):
                # Tags também podem ser usadas como IDs
                obj[key] = [snake_to_camel(str(tag)) if isinstance(tag, str) else tag for tag in value]
            else:
                # Continua recursivamente
                fix_all_ids_recursive(value, convert_to_camel)
    elif isinstance(obj, list):
        for item in obj:
            fix_all_ids_recursive(item, convert_to_camel)

def custom_openapi():
    # FORÇA regeneração SEMPRE (remove cache)
    # Remove qualquer cache que possa existir
    if hasattr(app, 'openapi_schema'):
        delattr(app, 'openapi_schema')
    # Também limpa cache do FastAPI interno
    app.openapi_schema = None
    
    # Sempre regenera para garantir que as correções sejam aplicadas
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # DEBUG: Vamos garantir que está sendo chamado
    logger.debug("Custom OpenAPI sendo gerado...")
    
    # Converte TODOS os operationId para camelCase (sem underscores, sem espaços)
    # FORÇA conversão mesmo que o FastAPI tenha gerado automaticamente
    # O FastAPI ignora operation_id dos decorators e gera baseado no nome da função!
    if "paths" in openapi_schema:
        for path, methods in openapi_schema["paths"].items():
            for method, details in methods.items():
                if "operationId" in details:
                    old_id = details["operationId"]
                    # SEMPRE converte para camelCase, removendo TODOS os underscores
                    new_id = snake_to_camel(old_id)
                    details["operationId"] = new_id
                    logger.info(f"operationId CONVERTIDO: {old_id} -> {new_id}")
                if "tags" in details and isinstance(details["tags"], list):
                    details["tags"] = [snake_to_camel(str(tag)) for tag in details["tags"]]
    
    # Converte TODOS os title nos schemas para camelCase (sem underscores, sem espaços)
    # O Open WebUI pode usar esses titles como IDs
    # PRIMEIRO converte explicitamente os titles dentro de properties
    if "components" in openapi_schema and "schemas" in openapi_schema["components"]:
        for schema_name, schema_def in openapi_schema["components"]["schemas"].items():
            if isinstance(schema_def, dict) and "properties" in schema_def:
                for prop_name, prop_def in schema_def["properties"].items():
                    if isinstance(prop_def, dict) and "title" in prop_def:
                        old_title = prop_def["title"]
                        new_title = snake_to_camel(old_title)
                        prop_def["title"] = new_title
                        logger.info(f"Property title CONVERTIDO {schema_name}.{prop_name}: {old_title} -> {new_title}")
            # Também converte o title do schema principal
            if isinstance(schema_def, dict) and "title" in schema_def:
                old_title = schema_def["title"]
                new_title = snake_to_camel(old_title)
                schema_def["title"] = new_title
                logger.info(f"Schema title CONVERTIDO {schema_name}: {old_title} -> {new_title}")
    
    # Depois aplica recursivamente em todo o resto
    fix_all_ids_recursive(openapi_schema, convert_to_camel=True)
    
    logger.info("Custom OpenAPI gerado com TODAS as conversões aplicadas")
    
    # Corrige nomes de schemas (chaves) - converte para camelCase também
    if "components" in openapi_schema and "schemas" in openapi_schema["components"]:
        schemas = openapi_schema["components"]["schemas"]
        new_schemas = {}
        for schema_name, schema_def in schemas.items():
            # Converte nome do schema para camelCase
            fixed_name = snake_to_camel(schema_name)
            new_schemas[fixed_name] = schema_def
            logger.debug(f"Schema: {schema_name} -> {fixed_name}")
        openapi_schema["components"]["schemas"] = new_schemas
        
        # Atualiza referências $ref para usar os nomes corrigidos
        def fix_refs(obj):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key == "$ref" and isinstance(value, str) and "#/components/schemas/" in value:
                        old_name = value.split("/")[-1]
                        fixed_name = snake_to_camel(old_name)
                        obj[key] = value.replace(old_name, fixed_name)
                    else:
                        fix_refs(value)
            elif isinstance(obj, list):
                for item in obj:
                    fix_refs(item)
        
        fix_refs(openapi_schema)
    
    logger.debug("Custom OpenAPI gerado com sucesso")
    # NÃO usa cache - sempre retorna novo schema
    return openapi_schema

app.openapi = custom_openapi

# Garante que o endpoint /openapi.json use nossa função customizada
@app.get("/openapi.json", include_in_schema=False)
async def get_openapi_json():
    """Endpoint explícito para retornar o OpenAPI schema corrigido"""
    return app.openapi()

# CORS para permitir chamadas do Open WebUI e outras interfaces
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especificar origens
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Handler para erros de validação (422) - mostra detalhes do erro
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handler para erros de validação - mostra detalhes úteis"""
    errors = exc.errors()
    error_details = []
    for error in errors:
        error_details.append({
            "field": ".".join(str(x) for x in error.get("loc", [])),
            "message": error.get("msg"),
            "type": error.get("type")
        })
    
    logger.warning(f"Erro de validação em {request.url.path}: {error_details}")
    
    return JSONResponse(
        status_code=422,
        content={
            "detail": error_details,
            "body": str(exc.body) if hasattr(exc, 'body') else None
        }
    )

# Inicializa componentes (singleton)
_orchestrator = None
_analisador = None
_custo_calc = None
_antt_calc = None
_roteirizador = None
_precificador = None


def get_orchestrator():
    """Retorna instância do orquestrador (singleton)"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = LogisticsOrchestrator()
    return _orchestrator


def get_analisador():
    """Retorna instância do analisador (singleton)"""
    global _analisador
    if _analisador is None:
        _analisador = AnaliseViabilidade()
    return _analisador


def get_custo_calc():
    """Retorna instância do calculador de custo (singleton)"""
    global _custo_calc
    if _custo_calc is None:
        _custo_calc = CustoOperacionalCalculator()
    return _custo_calc


def get_antt_calc():
    """Retorna instância do calculador ANTT (singleton)"""
    global _antt_calc
    if _antt_calc is None:
        _antt_calc = ANTTCalculator()
    return _antt_calc


def get_roteirizador():
    """Retorna instância do roteirizador (singleton) - usando Haversine"""
    global _roteirizador
    if _roteirizador is None:
        orchestrator = get_orchestrator()
        if not orchestrator.google_maps:
            raise HTTPException(
                status_code=500,
                detail="Google Maps não configurado. Configure GOOGLE_MAPS_API_KEY no .env"
            )
        
        # Cria GeocodingService usando a mesma API key
        from config import settings
        api_key = settings.GOOGLE_MAPS_API_KEY
        if not api_key:
            raise HTTPException(
                status_code=500,
                detail="GOOGLE_MAPS_API_KEY não configurada"
            )
        
        geocoding_service = GeocodingService(api_key=api_key)
        _roteirizador = RoteirizadorORTools(
            geocoding_service=geocoding_service
        )
    return _roteirizador


def get_precificador():
    """Retorna instância do precificador (singleton)"""
    global _precificador
    if _precificador is None:
        _precificador = Precificador(
            custo_calc=get_custo_calc(),
            antt_calc=get_antt_calc()
        )
    return _precificador


@app.get("/", tags=["Root"], operation_id="root")
async def root():
    """Endpoint raiz"""
    return {
        "name": "Oráculo Logístico API",
        "version": "1.0.0",
        "description": "API para análise de viabilidade de frete rodoviário",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


@app.get("/api/v1/health", response_model=HealthResponse, tags=["Health"], operation_id="healthCheck")
async def health_check():
    """Health check da API"""
    try:
        orchestrator = get_orchestrator()
        
        services = {
            "google_maps": orchestrator.google_maps is not None,
            "antt_calculator": True,
            "custo_calculator": True
        }
        
        return HealthResponse(
            status="healthy",
            version="1.0.0",
            services=services
        )
    except Exception as e:
        logger.error(f"Erro no health check: {e}")
        raise HTTPException(status_code=500, detail=f"Erro no health check: {str(e)}")


@app.post("/api/v1/analyze-frete", tags=["Analise"], operation_id="analyzeFrete")
async def analyze_frete(request: FreteRequest):
    """
    Analisa viabilidade de um frete individual
    
    Retorna analise completa com custo operacional detalhado, piso minimo ANTT, decisao (ACEITAR/AVALIAR/RECUSAR) e precos sugeridos
    """
    try:
        logger.info(f"Análise de frete solicitada: {request.origem} → {request.destino}")
        
        analisador = get_analisador()
        orchestrator = get_orchestrator()
        
        resultado = analisador.analisar_frete(
            origem=request.origem,
            destino=request.destino,
            distancia_km=request.distancia_km,
            tipo_veiculo=request.tipo_veiculo,
            preco_oferecido=request.preco_oferecido,
            tem_retorno_garantido=request.tem_retorno_garantido,
            peso_kg=request.peso_kg,
            google_maps_client=orchestrator.google_maps
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro desconhecido na análise')
            )
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao analisar frete: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao analisar frete: {str(e)}"
        )


@app.post("/api/v1/calculate-custo", tags=["Calculo"], operation_id="calculateCusto")
async def calculate_custo(request: CustoRequest):
    """
    Calcula custo operacional detalhado de uma rota
    
    Retorna breakdown completo: combustivel, pedagio, motorista, manutencao, depreciacao e outros
    """
    try:
        logger.info(f"Cálculo de custo solicitado: {request.distancia_km} km, {request.tipo_veiculo}")
        
        calc = get_custo_calc()
        
        resultado = calc.calcular_custo_operacional(
            distancia_km=request.distancia_km,
            tipo_veiculo=request.tipo_veiculo,
            tem_retorno_garantido=request.tem_retorno_garantido,
            preco_diesel=request.preco_diesel,
            diaria_motorista=request.diaria_motorista
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro desconhecido no cálculo')
            )
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao calcular custo: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao calcular custo: {str(e)}"
        )


@app.post("/api/v1/piso-antt", tags=["ANTT"], operation_id="pisoAntt")
async def piso_antt(request: PisoANTTRequest):
    """
    Calcula piso minimo ANTT usando calculadora oficial (scraping)
    
    Retorna piso minimo legal, coeficientes (CCD, CC) e valor de ida e retorno
    """
    try:
        logger.info(f"Cálculo de piso ANTT: {request.distancia_km} km, {request.numero_eixos} eixos")
        
        calc = get_antt_calc()
        
        resultado = calc.calculate_piso_antt(
            distancia_km=request.distancia_km,
            numero_eixos=request.numero_eixos,
            tem_retorno_vazio=request.tem_retorno_vazio,
            tipo_carga=request.tipo_carga
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro desconhecido no cálculo')
            )
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao calcular piso ANTT: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao calcular piso ANTT: {str(e)}"
        )


@app.post("/api/v1/analyze-batch", tags=["Analise"], operation_id="analyzeBatch")
async def analyze_batch(request: BatchRequest):
    """
    Analisa lote de rotas
    
    Retorna tabela formatada com analise de todas as rotas
    """
    try:
        num_rotas = len(request.rotas)
        logger.info(f"Análise em lote solicitada: {num_rotas} rotas")
        logger.info(f"Tempo estimado: ~{num_rotas * 3}s (3s por rota)")
        
        analisador = get_analisador()
        orchestrator = get_orchestrator()
        
        # Converte rotas para formato esperado (dict com tipo_veiculo por rota)
        rotas_formatadas = []
        for rota in request.rotas:
            rota_dict = {
                'origem': rota.origem,
                'destino': rota.destino,
            }
            if rota.preco:
                rota_dict['preco'] = rota.preco
            # Tipo de veículo específico da rota (usa padrão se não fornecido)
            if rota.tipo_veiculo:
                rota_dict['tipo_veiculo'] = rota.tipo_veiculo
            rotas_formatadas.append(rota_dict)
        
        logger.info(f"Iniciando processamento de {num_rotas} rotas...")
        resultado = analisador.analisar_lote(
            rotas=rotas_formatadas,
            tipo_veiculo=request.tipo_veiculo,
            tem_retorno_garantido=request.tem_retorno_garantido,
            google_maps_client=orchestrator.google_maps
        )
        logger.info(f"Processamento concluído: {resultado.get('processadas', 0)} rotas processadas, {resultado.get('erros', 0)} erros")
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro desconhecido na análise')
            )
        
        # Garante que a chave 'tabela' existe para compatibilidade com openwebui_tools
        if 'tabela_formatada' in resultado:
            resultado['tabela'] = resultado['tabela_formatada']
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao analisar lote: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao analisar lote: {str(e)}"
        )


@app.post("/api/v1/calcular-com-agentes", tags=["Agentes"], operation_id="calcularComAgentes")
async def calcular_com_agentes(request: CalculoRequest):
    """
    Executa calculos usando agentes especializados
    
    Tipos de calculo disponiveis: deterministico (calculos exatos), heuristico (estimativas), algebrico (otimizacao) e estatistico (analise estatistica). Retorna resultados de cada agente e consenso final.
    """
    try:
        logger.info(f"Cálculo com agentes solicitado: {request.operacao}")
        
        from agentes_calculo import OrquestradorAgentesCalculo
        from agentes_crewai import CrewAICalculoOrchestrator
        
        if request.usar_crewai:
            # Usa CrewAI para orquestração multi-agente
            try:
                orchestrator = CrewAICalculoOrchestrator()
                
                # Extrai parâmetros para análise de frete (se aplicável)
                if request.operacao == "analisar_frete_completo":
                    resultado = orchestrator.analisar_frete_completo(
                        origem=request.parametros.get('origem', ''),
                        destino=request.parametros.get('destino', ''),
                        distancia_km=request.parametros.get('distancia_km', 0),
                        tipo_veiculo=request.parametros.get('tipo_veiculo', 'carreta'),
                        preco_oferecido=request.parametros.get('preco_oferecido')
                    )
                    return resultado
                else:
                    # Para outras operações, usa orquestrador direto
                    orquestrador = OrquestradorAgentesCalculo()
                    resultados = orquestrador.calcular(
                        request.operacao,
                        request.parametros,
                        request.tipos_calculo
                    )
                    
                    consenso = orquestrador.calcular_com_consenso(
                        request.operacao,
                        request.parametros
                    )
                    
                    return {
                        "success": True,
                        "metodo": "crewai",
                        "resultados": {t: {
                            "valor": r.valor,
                            "confianca": r.confianca,
                            "metodo": r.metodo,
                            "explicacao": r.explicacao
                        } for t, r in resultados.items()},
                        "consenso": consenso
                    }
            
            except ImportError:
                logger.warning("CrewAI não disponível, usando orquestrador direto")
                request.usar_crewai = False
            except Exception as e:
                # Captura erros de configuração (API key faltando, etc)
                error_msg = str(e).lower()
                if 'api_key' in error_msg or 'api key' in error_msg or 'openai' in error_msg:
                    logger.warning(f"CrewAI não configurado corretamente (API key faltando): {e}. Usando orquestrador direto.")
                    request.usar_crewai = False
                else:
                    # Re-lança outros erros
                    raise
        
        if not request.usar_crewai:
            # Usa orquestrador direto (sem CrewAI)
            orquestrador = OrquestradorAgentesCalculo()
            
            resultados = orquestrador.calcular(
                request.operacao,
                request.parametros,
                request.tipos_calculo
            )
            
            consenso = orquestrador.calcular_com_consenso(
                request.operacao,
                request.parametros
            )
            
            return {
                "success": True,
                "metodo": "direto",
                "resultados": {t: {
                    "valor": r.valor,
                    "confianca": r.confianca,
                    "metodo": r.metodo,
                    "explicacao": r.explicacao
                } for t, r in resultados.items()},
                "consenso": consenso
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao calcular com agentes: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao calcular com agentes: {str(e)}"
        )


# ============================================
# ENDPOINTS DE ROTEIRIZAÇÃO E PRECIFICAÇÃO
# ============================================

@app.post("/api/v1/matriz-distancias", tags=["Roteiro"], operation_id="matrizDistancias")
async def matriz_distancias(request: MatrizDistanciasRequest):
    """
    Gera matriz de distâncias entre múltiplos locais
    
    Retorna matriz de distâncias e tempos entre todos os locais fornecidos.
    Usado para alimentar algoritmos de roteirização.
    """
    try:
        if len(request.locais) < 2:
            raise HTTPException(
                status_code=400,
                detail="Forneca pelo menos 2 locais"
            )
        
        if len(request.locais) > 25:
            raise HTTPException(
                status_code=400,
                detail="Maximo de 25 locais permitido por requisicao"
            )
        
        orchestrator = get_orchestrator()
        if not orchestrator.google_maps:
            raise HTTPException(
                status_code=500,
                detail="Google Maps nao configurado"
            )
        
        result = orchestrator.google_maps.calculate_distance_matrix(
            origins=request.locais,
            destinations=request.locais
        )
        
        if not result.get('success'):
            raise HTTPException(
                status_code=400,
                detail=result.get('error', 'Erro ao calcular matriz de distancias')
            )
        
        return {
            'success': True,
            'locais': request.locais,
            'matrix': result['matrix']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao gerar matriz de distancias: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao gerar matriz: {str(e)}"
        )


@app.post("/api/v1/roteirizar", response_model=RoteiroResponse, tags=["Roteiro"], operation_id="roteirizar")
async def roteirizar(request: RoteiroRequest):
    """
    Roteiriza e otimiza sequencia de paradas
    
    Recebe lista de paradas e retorna rota otimizada com menor distancia total.
    Usa algoritmo Nearest Neighbor + 2-opt para otimizacao.
    """
    try:
        logger.debug(f"Request recebido: {len(request.paradas)} paradas, base={request.base}")
        if len(request.paradas) == 0:
            raise HTTPException(
                status_code=400,
                detail="Lista de paradas vazia"
            )
        
        if len(request.paradas) > 20:
            raise HTTPException(
                status_code=400,
                detail="Maximo de 20 paradas permitido no MVP"
            )
        
        roteirizador = get_roteirizador()
        
        # Converte paradas para formato esperado
        paradas_dict = [
            {
                'local': p.local,
                'tipo': p.tipo,
                'peso_kg': p.peso_kg,
                'volume_m3': p.volume_m3
            }
            for p in request.paradas
        ]
        
        resultado = roteirizador.roteirizar_simples(
            paradas=paradas_dict,
            base=request.base,
            retornar_base=request.retornar_base
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro ao roteirizar')
            )
        
        # RoteirizadorORTools retorna 'rotas' (lista), pega a primeira rota
        rotas = resultado.get('rotas', [])
        if not rotas:
            raise HTTPException(
                status_code=400,
                detail="Nenhuma rota foi gerada"
            )
        
        # Pega a primeira rota (roteirizar_simples sempre retorna 1 rota)
        rota = rotas[0]
        sequencia = rota.get('sequencia_otimizada', [])
        
        # Converte para formato de resposta
        rota_otimizada = []
        for p in sequencia:
            if p.get('tipo') != 'base' or p.get('ordem') == 0:
                rota_otimizada.append(ParadaSequenciada(
                    ordem=p.get('ordem', 0),
                    local=p.get('local', ''),
                    tipo=p.get('tipo', 'entrega'),
                    distancia_acumulada_km=p.get('distancia_acumulada_km', 0),
                    horario_chegada=p.get('horario_chegada', '')
                ))
        
        return RoteiroResponse(
            success=True,
            rota_otimizada=rota_otimizada,
            distancia_total_km=rota.get('distancia_total_km', 0),
            tempo_total_min=rota.get('tempo_total_min', 0),
            num_paradas=rota.get('paradas_count', 0),
            link_google_maps=rota.get('link_google_maps', ''),
            algoritmo_usado=resultado.get('algoritmo', 'OR-Tools VRP')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao roteirizar: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao roteirizar: {str(e)}"
        )


@app.post("/api/v1/precificar-rota", response_model=PrecificacaoRotaResponse, tags=["Roteiro"], operation_id="precificarRota")
async def precificar_rota(request: PrecificacaoRotaRequest):
    """
    Precifica rota comparando frota propria vs spot
    
    Calcula custo real da frota propria (com rateio) e precificacao spot.
    Retorna comparativo e recomendacao.
    """
    try:
        precificador = get_precificador()
        
        # Calcula custo frota propria
        custo_frota = precificador.calcular_custo_frota_propria(
            distancia_km=request.distancia_km,
            tipo_veiculo=request.tipo_veiculo,
            tem_retorno_garantido=request.tem_retorno_garantido,
            preco_diesel=request.preco_diesel,
            diaria_motorista=request.diaria_motorista
        )
        
        if not custo_frota.get('success'):
            raise HTTPException(
                status_code=400,
                detail=custo_frota.get('error', 'Erro ao calcular custo frota')
            )
        
        # Calcula precificacao spot
        precificacao_spot = precificador.precificar_spot(
            distancia_km=request.distancia_km,
            tipo_veiculo=request.tipo_veiculo,
            tem_retorno_vazio=request.tem_retorno_vazio,
            tipo_carga=request.tipo_carga
        )
        
        if not precificacao_spot.get('success'):
            raise HTTPException(
                status_code=400,
                detail=precificacao_spot.get('error', 'Erro ao precificar spot')
            )
        
        # Compara frota vs spot
        comparativo_result = precificador.comparar_frota_spot(
            distancia_km=request.distancia_km,
            tipo_veiculo=request.tipo_veiculo,
            tem_retorno_garantido=request.tem_retorno_garantido,
            tem_retorno_vazio=request.tem_retorno_vazio,
            tipo_carga=request.tipo_carga,
            preco_diesel=request.preco_diesel,
            diaria_motorista=request.diaria_motorista,
            frota_disponivel=request.frota_disponivel
        )
        
        if not comparativo_result.get('success'):
            raise HTTPException(
                status_code=400,
                detail=comparativo_result.get('error', 'Erro ao comparar')
            )
        
        return PrecificacaoRotaResponse(
            success=True,
            distancia_total_km=request.distancia_km,
            veiculo=request.tipo_veiculo,
            frota_propria=CustoFrotaPropria(
                combustivel=custo_frota['combustivel'],
                motorista=custo_frota['motorista'],
                pedagio=custo_frota['pedagio'],
                manutencao=custo_frota['manutencao'],
                depreciacao=custo_frota['depreciacao'],
                rateio_fixo=custo_frota['rateio_fixo'],
                total=custo_frota['total']
            ),
            spot=PrecificacaoSpot(
                piso_antt=precificacao_spot['piso_antt'],
                preco_minimo=precificacao_spot['preco_minimo'],
                preco_ideal=precificacao_spot['preco_ideal'],
                preco_premium=precificacao_spot['preco_premium']
            ),
            comparativo=ComparativoFrotaSpot(
                custo_frota=comparativo_result['custo_frota'],
                custo_spot_minimo=comparativo_result['custo_spot_minimo'],
                custo_spot_medio=comparativo_result['custo_spot_medio'],
                economia_frota=comparativo_result['economia_frota'],
                economia_percentual=comparativo_result['economia_percentual'],
                recomendacao=comparativo_result['recomendacao'],
                justificativa=comparativo_result['justificativa']
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao precificar rota: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao precificar: {str(e)}"
        )


@app.post("/api/v1/comparar-frota-spot", tags=["Roteiro"], operation_id="compararFrotaSpot")
async def comparar_frota_spot(request: CompararFrotaSpotRequest):
    """
    Compara custo frota propria vs spot e recomenda melhor opcao
    
    Retorna comparativo detalhado com recomendacao baseada em regras de negocio.
    """
    try:
        precificador = get_precificador()
        
        resultado = precificador.comparar_frota_spot(
            distancia_km=request.distancia_km,
            tipo_veiculo=request.tipo_veiculo,
            tem_retorno_garantido=request.tem_retorno_garantido,
            tem_retorno_vazio=request.tem_retorno_vazio,
            tipo_carga=request.tipo_carga,
            preco_diesel=request.preco_diesel,
            diaria_motorista=request.diaria_motorista,
            frota_disponivel=request.frota_disponivel
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro ao comparar')
            )
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao comparar frota vs spot: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao comparar: {str(e)}"
        )


# Singleton do roteirizador completo
_roteirizador_completo = None

def get_roteirizador_completo():
    global _roteirizador_completo
    if _roteirizador_completo is None:
        from config import settings
        if not settings.GOOGLE_MAPS_API_KEY:
            raise HTTPException(status_code=500, detail="Google Maps API key não configurada")
        _roteirizador_completo = RoteirizadorCompleto(google_maps_api_key=settings.GOOGLE_MAPS_API_KEY)
    return _roteirizador_completo


@app.post("/api/v1/roteirizar-completo", tags=["Roteiro"], operation_id="roteirizarCompleto")
async def roteirizar_completo(request: RoteirizacaoCompletaRequest):
    """
    Roteiriza, calcula custos e compara com budget em UMA única chamada.
    
    Esta é a ferramenta principal para roteirização:
    1. Otimiza sequência de paradas (Nearest Neighbor + 2-opt)
    2. Calcula custo operacional
    3. Calcula piso ANTT
    4. Calcula preços sugeridos (mínimo, ideal, premium)
    5. Compara com budget (se fornecido)
    6. Gera insights e recomendações
    
    Retorna tudo em formato estruturado + texto formatado para exibição.
    """
    try:
        roteirizador = get_roteirizador_completo()
        
        # Converte paradas para o formato esperado
        paradas = []
        for p in request.paradas:
            parada = {"local": p.local}
            if p.tipo:
                parada["tipo"] = p.tipo
            if p.peso_kg:
                parada["peso_kg"] = p.peso_kg
            if p.volume_m3:
                parada["volume_m3"] = p.volume_m3
            paradas.append(parada)
        
        # Calcula volume e peso totais (prioriza request direto, senão soma das paradas)
        volume_total = request.volume_m3
        peso_total = request.peso_kg
        
        if volume_total is None:
            volume_total = sum(p.get('volume_m3', 0) for p in paradas if p.get('volume_m3'))
            volume_total = volume_total if volume_total > 0 else None
        
        if peso_total is None:
            peso_total = sum(p.get('peso_kg', 0) for p in paradas if p.get('peso_kg'))
            peso_total = peso_total if peso_total > 0 else None
        
        # Calcula max_paradas_por_rota baseado no número de paradas
        # Limita a 20 (limite do Google Maps) ou usa o número de paradas se menor
        num_paradas = len(paradas)
        max_paradas = min(20, max(1, num_paradas))  # Entre 1 e 20
        
        resultado = roteirizador.roteirizar_com_custos(
            paradas=paradas,
            base=request.base,
            veiculo=request.veiculo,
            retornar_base=request.retornar_base,
            budget=request.budget,
            tem_retorno_garantido=request.tem_retorno_garantido,
            hora_saida=request.hora_saida,
            tipo_carga=request.tipo_carga,
            max_paradas_por_rota=max_paradas
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro ao roteirizar')
            )
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao roteirizar completo: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao roteirizar: {str(e)}"
        )


@app.post("/api/v1/interpretar-tabela", tags=["Tabelas"], operation_id="interpretarTabela")
async def interpretar_tabela(request: Dict = Body(...)):
    """
    Interpreta tabela/arquivo e extrai TODOS os pontos de entrega automaticamente.
    
    Esta ferramenta garante que nenhum ponto seja perdido na extração.
    """
    try:
        interpretador = InterpretadorTabela()
        
        dados_tabela = request.get('dados_tabela')
        if not dados_tabela:
            raise HTTPException(
                status_code=400,
                detail="Campo 'dados_tabela' é obrigatório"
            )
        
        resultado = interpretador.interpretar_tabela(
            dados_tabela=dados_tabela,
            colunas_endereco=request.get('colunas_endereco'),
            coluna_rua=request.get('coluna_rua'),
            coluna_numero=request.get('coluna_numero'),
            coluna_cidade=request.get('coluna_cidade'),
            coluna_uf=request.get('coluna_uf'),
            remover_duplicatas=request.get('remover_duplicatas', True)
        )
        
        if not resultado.get('success'):
            raise HTTPException(
                status_code=400,
                detail=resultado.get('error', 'Erro ao interpretar tabela')
            )
        
        return resultado
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao interpretar tabela: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao interpretar tabela: {str(e)}"
        )


@app.post("/api/v1/roteirizar-multiplas", response_model=RoteirizacaoMultiplaResponse, tags=["Roteiro"], operation_id="roteirizarMultiplas")
async def roteirizar_multiplas(request: RoteirizacaoMultiplaRequest):
    """
    Roteiriza múltiplas rotas de uma vez e calcula custos para cada uma.
    
    Esta tool processa automaticamente todas as rotas fornecidas e retorna:
    - Resultado completo de cada rota (distância, custo, ANTT, margens)
    - Resumo agregado (custo total, budget utilizado, etc.)
    - Texto formatado para exibição
    
    Use esta tool quando precisar processar múltiplas rotas propostas.
    """
    try:
        roteirizador = get_roteirizador_completo()
        
        rotas_processadas = []
        custo_total = 0
        distancia_total = 0
        piso_antt_total = 0
        
        for rota_def in request.rotas:
            # Converte paradas para formato esperado
            paradas = []
            for p in rota_def.paradas:
                parada = {"local": p.local}
                if p.tipo:
                    parada["tipo"] = p.tipo
                if p.peso_kg:
                    parada["peso_kg"] = p.peso_kg
                if p.volume_m3:
                    parada["volume_m3"] = p.volume_m3
                paradas.append(parada)
            
            # Processa esta rota
            resultado = roteirizador.roteirizar_com_custos(
                paradas=paradas,
                base=rota_def.base,
                veiculo=rota_def.veiculo,
                retornar_base=True,
                budget=rota_def.budget,
                tipo_carga="geral"
            )
            
            if resultado.get('success'):
                rotas_processadas.append({
                    'nome': rota_def.nome,
                    'success': True,
                    'dados': resultado
                })
                # Acessa dados do resumo (estrutura do RoteirizadorCompletoV2)
                resumo = resultado.get('resumo', {})
                custo_total += resumo.get('custo_operacional_total', 0)
                distancia_total += resumo.get('distancia_total_km', 0)
                piso_antt_total += resumo.get('piso_antt_total', 0)
            else:
                rotas_processadas.append({
                    'nome': rota_def.nome,
                    'success': False,
                    'error': resultado.get('error', 'Erro desconhecido')
                })
        
        # Resumo total
        resumo_total = {
            'num_rotas': len(request.rotas),
            'rotas_sucesso': sum(1 for r in rotas_processadas if r.get('success')),
            'rotas_erro': sum(1 for r in rotas_processadas if not r.get('success')),
            'custo_total': round(custo_total, 2),
            'distancia_total_km': round(distancia_total, 2),
            'piso_antt_total': round(piso_antt_total, 2),
            'budget_total': request.budget_total,
            'dentro_budget': request.budget_total is None or custo_total <= request.budget_total,
            'percentual_utilizado': round((custo_total / request.budget_total * 100), 2) if request.budget_total else None,
            'diferenca_budget': round(request.budget_total - custo_total, 2) if request.budget_total else None
        }
        
        # Formata texto completo
        texto_formatado = f"""
✅ ROTEIRIZAÇÃO MÚLTIPLA COMPLETA
==================================
📊 Total de Rotas: {resumo_total['num_rotas']}
✅ Sucesso: {resumo_total['rotas_sucesso']}
❌ Erros: {resumo_total['rotas_erro']}

"""
        
        for rota_result in rotas_processadas:
            if rota_result.get('success'):
                dados = rota_result['dados']
                # RoteirizadorCompletoV2 retorna 'rotas' (lista), 'resumo' e 'texto_formatado'
                # USA o texto_formatado diretamente se disponível (mais completo)
                if dados.get('texto_formatado'):
                    texto_formatado += f"""
🚛 {rota_result['nome'].upper()}
{'=' * 50}
{dados['texto_formatado']}
"""
                else:
                    # Fallback: monta manualmente
                    rotas = dados.get('rotas', [])
                    resumo = dados.get('resumo', {})
                    veiculo_info = dados.get('veiculo', {})
                    base_info = dados.get('base', 'N/A')
                    
                    # Se tem múltiplas rotas, mostra cada uma
                    if rotas:
                        for idx, rota in enumerate(rotas):
                            nome_rota = rota.get('nome', f"{rota_result['nome']} - Rota {idx + 1}")
                            precos_rota = rota.get('custos', {})
                            
                            texto_formatado += f"""
🚛 {nome_rota.upper()}
{'=' * 50}
📍 Base: {base_info}
🚛 Veículo: {veiculo_info.get('tipo', 'N/A').upper()}
📋 Paradas: {rota.get('paradas_count', 0)}
📏 Distância: {rota.get('distancia_total_km', 0):.2f} km
⏱️ Tempo: {rota.get('tempo_formatado', 'N/A')}

💰 CUSTOS:
- Custo Operacional: R$ {precos_rota.get('custo_operacional', 0):,.2f}
- Piso ANTT: R$ {precos_rota.get('piso_antt', 0):,.2f}
- Preço Mínimo: R$ {precos_rota.get('preco_minimo_sugerido', 0):,.2f}
- Preço Ideal: R$ {precos_rota.get('preco_ideal_sugerido', 0):,.2f}
- Preço Premium: R$ {precos_rota.get('preco_premium_sugerido', 0):,.2f}

🗺️ Google Maps: {rota.get('link_google_maps', 'N/A')}

"""
                    else:
                        # Fallback: usa resumo se não tem rotas individuais
                        precos_resumo = resumo.get('precos_sugeridos', {})
                        texto_formatado += f"""
🚛 {rota_result['nome'].upper()}
{'=' * 50}
📍 Base: {base_info}
🚛 Veículo: {veiculo_info.get('tipo', 'N/A').upper()}
📋 Paradas: {resumo.get('paradas_totais', 0)}
📏 Distância: {resumo.get('distancia_total_km', 0):.2f} km

💰 CUSTOS:
- Custo Operacional: R$ {resumo.get('custo_operacional_total', 0):,.2f}
- Piso ANTT: R$ {resumo.get('piso_antt_total', 0):,.2f}
- Preço Mínimo: R$ {precos_resumo.get('preco_minimo', 0):,.2f}
- Preço Ideal: R$ {precos_resumo.get('preco_ideal', 0):,.2f}
- Preço Premium: R$ {precos_resumo.get('preco_premium', 0):,.2f}

"""
            else:
                texto_formatado += f"""
❌ {rota_result['nome'].upper()}
{'=' * 50}
ERRO: {rota_result.get('error', 'Erro desconhecido')}

"""
        
        texto_formatado += f"""
📊 RESUMO TOTAL
{'=' * 50}
💰 Custo Total: R$ {resumo_total['custo_total']:,.2f}
📏 Distância Total: {resumo_total['distancia_total_km']:,.2f} km
📋 Piso ANTT Total: R$ {resumo_total['piso_antt_total']:,.2f}
"""
        
        if request.budget_total:
            if resumo_total['dentro_budget']:
                texto_formatado += f"""
✅ Budget Total: R$ {request.budget_total:,.2f}
   Utilizado: {resumo_total['percentual_utilizado']:.1f}%
   Folga: R$ {resumo_total['diferenca_budget']:,.2f}
"""
            else:
                texto_formatado += f"""
🔴 Budget Total: R$ {request.budget_total:,.2f}
   EXCEDE em: R$ {abs(resumo_total['diferenca_budget']):,.2f}
   Utilizado: {resumo_total['percentual_utilizado']:.1f}%
"""
        
        return RoteirizacaoMultiplaResponse(
            success=True,
            rotas_processadas=rotas_processadas,
            resumo_total=resumo_total,
            texto_formatado=texto_formatado
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao roteirizar múltiplas rotas: {e}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao roteirizar múltiplas rotas: {str(e)}"
        )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handler global para exceções não tratadas"""
    logger.error(f"Exceção não tratada: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Erro interno do servidor",
            "detail": str(exc) if logger.level == "DEBUG" else "Erro interno"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=9999,
        reload=True,
        log_level="info"
    )

