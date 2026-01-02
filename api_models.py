#!/usr/bin/env python3
"""
Modelos Pydantic para validacao de requisicoes da API
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Union, Dict


class FreteRequest(BaseModel):
    """Modelo para requisicao de analise de frete"""
    origem: str = Field(..., title="origem", description="Cidade e UF de origem (ex: Limeira SP)")
    destino: str = Field(..., title="destino", description="Cidade e UF de destino (ex: Goiania GO)")
    tipo_veiculo: str = Field(default="carreta", title="tipo_veiculo", description="Tipo de veiculo: vuc, toco, truck, carreta, bitrem, rodotrem")
    preco_oferecido: Optional[float] = Field(default=None, title="preco_oferecido", description="Preco oferecido pelo cliente em reais")
    tem_retorno_garantido: bool = Field(default=False, title="tem_retorno_garantido", description="Se tem retorno com carga garantido")
    distancia_km: Optional[float] = Field(default=None, title="distancia_km", description="Distancia em km (calcula via Google Maps se nao fornecido)")
    peso_kg: Optional[float] = Field(default=None, title="peso_kg", description="Peso da carga em kg")
    
    class Config:
        json_schema_extra = {
            "example": {
                "origem": "Limeira SP",
                "destino": "Goiania GO",
                "tipo_veiculo": "carreta",
                "preco_oferecido": 8000.0,
                "tem_retorno_garantido": False
            }
        }


class CustoRequest(BaseModel):
    """Modelo para requisicao de calculo de custo operacional"""
    distancia_km: float = Field(..., title="distancia_km", description="Distancia em quilometros")
    tipo_veiculo: str = Field(default="carreta", title="tipo_veiculo", description="Tipo de veiculo")
    tem_retorno_garantido: bool = Field(default=False, title="tem_retorno_garantido", description="Se tem retorno garantido")
    preco_diesel: Optional[float] = Field(default=None, title="preco_diesel", description="Preco do diesel por litro")
    diaria_motorista: Optional[float] = Field(default=None, title="diaria_motorista", description="Diaria do motorista")
    
    class Config:
        json_schema_extra = {
            "example": {
                "distancia_km": 953,
                "tipo_veiculo": "carreta",
                "tem_retorno_garantido": False
            }
        }


class PisoANTTRequest(BaseModel):
    """Modelo para requisicao de calculo de piso ANTT"""
    distancia_km: float = Field(..., title="distancia_km", description="Distancia em quilometros")
    numero_eixos: int = Field(..., title="numero_eixos", description="Numero de eixos (2, 3, 4, 5, 6, 7 ou 9)")
    tem_retorno_vazio: bool = Field(default=True, title="tem_retorno_vazio", description="Se ha retorno vazio")
    tipo_carga: str = Field(default="geral", title="tipo_carga", description="Tipo de carga: geral, fragil, perigosa, refrigerada, granel")
    
    class Config:
        json_schema_extra = {
            "example": {
                "distancia_km": 953,
                "numero_eixos": 6,
                "tem_retorno_vazio": True,
                "tipo_carga": "geral"
            }
        }


class RotaItem(BaseModel):
    """Item de rota para analise em lote"""
    origem: str = Field(..., title="origem")
    destino: str = Field(..., title="destino")
    preco: Optional[float] = Field(default=None, title="preco")
    tipo_veiculo: Optional[str] = Field(default=None, title="tipo_veiculo", description="Tipo de veiculo para esta rota (vuc, toco, truck, carreta, bitrem, rodotrem). Se nao fornecido, usa o padrao do lote.")


class BatchRequest(BaseModel):
    """Modelo para requisicao de analise em lote"""
    rotas: List[RotaItem] = Field(..., title="rotas", description="Lista de rotas para analisar")
    tipo_veiculo: str = Field(default="carreta", title="tipo_veiculo", description="Tipo de veiculo padrao")
    tem_retorno_garantido: bool = Field(default=False, title="tem_retorno_garantido", description="Se tem retorno garantido")
    
    class Config:
        json_schema_extra = {
            "example": {
                "rotas": [
                    {"origem": "Limeira SP", "destino": "Goiania GO", "preco": 8000},
                    {"origem": "Limeira SP", "destino": "Sinop MT"},
                    {"origem": "Limeira SP", "destino": "Betim MG"}
                ],
                "tipo_veiculo": "carreta",
                "tem_retorno_garantido": False
            }
        }


class HealthResponse(BaseModel):
    """Resposta de health check"""
    status: str = Field(..., title="status")
    version: str = Field(..., title="version")
    services: dict = Field(..., title="services")


class CalculoRequest(BaseModel):
    """Modelo para requisicao de calculo com agentes"""
    operacao: str = Field(..., title="operacao", description="Tipo de operacao (custo_operacional, piso_antt, otimizar_preco, etc)")
    parametros: dict = Field(..., title="parametros", description="Parametros do calculo")
    tipos_calculo: Optional[List[str]] = Field(
        default=None,
        title="tipos_calculo",
        description="Tipos de calculo a usar: deterministico, heuristico, algebrico, estatistico (None = todos)"
    )
    usar_crewai: bool = Field(default=False, title="usar_crewai", description="Usar orquestracao CrewAI (multi-agente)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "operacao": "custo_operacional",
                "parametros": {
                    "distancia_km": 953,
                    "tipo_veiculo": "carreta",
                    "tem_retorno_garantido": False
                },
                "tipos_calculo": ["deterministico", "heuristico"],
                "usar_crewai": False
            }
        }


class ValidationError(BaseModel):
    """Erro de validacao de campo"""
    loc: List[Union[str, int]] = Field(..., title="loc", description="Localizacao do erro")
    msg: str = Field(..., title="msg", description="Mensagem de erro")
    type: str = Field(..., title="type", description="Tipo de erro")


class HTTPValidationError(BaseModel):
    """Erro de validacao HTTP"""
    detail: List[ValidationError] = Field(..., title="detail", description="Lista de erros de validacao")


# ============================================
# MODELOS PARA ROTEIRIZAÇÃO E PRECIFICAÇÃO
# ============================================

class Parada(BaseModel):
    """Parada na rota"""
    local: str = Field(..., title="local", description="Endereço completo quando disponível (ex: 'Av Interlagos 3665, São Paulo, SP') ou cidade e UF (ex: 'Campinas SP'). Endereço completo melhora precisão da geocodificação.")
    tipo: Optional[str] = Field(default="entrega", title="tipo", description="Tipo: coleta ou entrega")
    peso_kg: Optional[float] = Field(default=0, title="peso_kg", description="Peso a coletar/entregar em kg")
    volume_m3: Optional[float] = Field(default=0, title="volume_m3", description="Volume em m3")
    observacao: Optional[str] = Field(default="", title="observacao", description="Observacoes sobre a parada")
    
    class Config:
        json_schema_extra = {
            "example": {
                "local": "Campinas SP",
                "tipo": "entrega",
                "peso_kg": 5000,
                "volume_m3": 10
            }
        }


class RoteiroRequest(BaseModel):
    """Modelo para requisicao de roteirizacao"""
    paradas: List[Parada] = Field(..., title="paradas", description="Lista de paradas (coletas/entregas)")
    veiculo: str = Field(default="carreta", title="veiculo", description="Tipo de veiculo: vuc, toco, truck, carreta, bitrem, rodotrem")
    base: str = Field(..., title="base", description="Base de saida/retorno. Use endereço completo quando disponível (ex: 'Rua X, Barueri, SP') ou cidade e UF (ex: 'Barueri SP')")
    retornar_base: bool = Field(default=True, title="retornar_base", description="Se deve retornar a base ao final")
    
    class Config:
        json_schema_extra = {
            "example": {
                "paradas": [
                    {"local": "Campinas SP", "tipo": "entrega"},
                    {"local": "Jundiai SP", "tipo": "entrega"},
                    {"local": "Sorocaba SP", "tipo": "entrega"}
                ],
                "veiculo": "truck",
                "base": "Limeira SP",
                "retornar_base": True
            }
        }


class ParadaSequenciada(BaseModel):
    """Parada com sequencia na rota otimizada"""
    sequencia: int = Field(..., title="sequencia", description="Ordem na rota (1, 2, 3...)")
    local: str = Field(..., title="local", description="Cidade e UF")
    tipo: str = Field(..., title="tipo", description="Tipo: coleta ou entrega")
    distancia_anterior_km: float = Field(..., title="distancia_anterior_km", description="Distancia da parada anterior")
    tempo_anterior_min: int = Field(..., title="tempo_anterior_min", description="Tempo da parada anterior em minutos")
    chegada_estimada: str = Field(..., title="chegada_estimada", description="Horario estimado de chegada (HH:MM)")


class RoteiroResponse(BaseModel):
    """Resposta de roteirizacao"""
    success: bool = Field(..., title="success")
    rota_otimizada: List[ParadaSequenciada] = Field(..., title="rota_otimizada", description="Rota otimizada com sequencia de paradas")
    distancia_total_km: float = Field(..., title="distancia_total_km", description="Distancia total da rota em km")
    tempo_total_min: int = Field(..., title="tempo_total_min", description="Tempo total estimado em minutos")
    num_paradas: int = Field(..., title="num_paradas", description="Numero de paradas")
    link_google_maps: str = Field(..., title="link_google_maps", description="Link para visualizar rota no Google Maps")
    algoritmo_usado: str = Field(..., title="algoritmo_usado", description="Algoritmo usado para otimizacao")


class MatrizDistanciasRequest(BaseModel):
    """Modelo para requisicao de matriz de distancias"""
    locais: List[str] = Field(..., title="locais", description="Lista de locais (cidade UF)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "locais": ["Limeira SP", "Campinas SP", "Jundiai SP", "Sorocaba SP"]
            }
        }


class CustoFrotaPropria(BaseModel):
    """Custo detalhado de frota propria"""
    combustivel: float = Field(..., title="combustivel")
    motorista: float = Field(..., title="motorista")
    pedagio: float = Field(..., title="pedagio")
    manutencao: float = Field(..., title="manutencao")
    depreciacao: float = Field(..., title="depreciacao")
    rateio_fixo: float = Field(..., title="rateio_fixo", description="Rateio de custos fixos da frota")
    total: float = Field(..., title="total")


class PrecificacaoSpot(BaseModel):
    """Precificacao para mercado spot"""
    piso_antt: float = Field(..., title="piso_antt", description="Piso minimo ANTT")
    preco_minimo: float = Field(..., title="preco_minimo", description="Preco minimo (piso + 15%)")
    preco_ideal: float = Field(..., title="preco_ideal", description="Preco ideal (piso + 25%)")
    preco_premium: float = Field(..., title="preco_premium", description="Preco premium (piso + 35%)")


class ComparativoFrotaSpot(BaseModel):
    """Comparativo entre frota propria e spot"""
    custo_frota: float = Field(..., title="custo_frota", description="Custo total frota propria")
    custo_spot_minimo: float = Field(..., title="custo_spot_minimo", description="Custo spot minimo (piso ANTT)")
    custo_spot_medio: float = Field(..., title="custo_spot_medio", description="Custo spot medio estimado")
    economia_frota: float = Field(..., title="economia_frota", description="Economia usando frota (se positivo)")
    economia_percentual: float = Field(..., title="economia_percentual", description="Economia percentual")
    recomendacao: str = Field(..., title="recomendacao", description="Recomendacao: USAR_FROTA, TERCEIRIZAR, AVALIAR")
    justificativa: str = Field(..., title="justificativa", description="Justificativa da recomendacao")


class PrecificacaoRotaRequest(BaseModel):
    """Modelo para requisicao de precificacao de rota"""
    distancia_km: float = Field(..., title="distancia_km", description="Distancia total da rota em km")
    tipo_veiculo: str = Field(default="carreta", title="tipo_veiculo", description="Tipo de veiculo")
    tem_retorno_garantido: bool = Field(default=False, title="tem_retorno_garantido", description="Se tem retorno com carga garantido")
    tem_retorno_vazio: bool = Field(default=True, title="tem_retorno_vazio", description="Se ha retorno vazio (para piso ANTT)")
    tipo_carga: str = Field(default="geral", title="tipo_carga", description="Tipo de carga: geral, fragil, perigosa, refrigerada, granel")
    preco_diesel: Optional[float] = Field(default=None, title="preco_diesel", description="Preco do diesel por litro")
    diaria_motorista: Optional[float] = Field(default=None, title="diaria_motorista", description="Diaria do motorista")
    frota_disponivel: bool = Field(default=True, title="frota_disponivel", description="Se a frota esta disponivel")
    
    class Config:
        json_schema_extra = {
            "example": {
                "distancia_km": 364,
                "tipo_veiculo": "truck",
                "tem_retorno_garantido": False,
                "tem_retorno_vazio": True,
                "tipo_carga": "geral",
                "frota_disponivel": True
            }
        }


class CompararFrotaSpotRequest(BaseModel):
    """Modelo para requisicao de comparativo frota vs spot"""
    distancia_km: float = Field(..., title="distancia_km", description="Distancia total da rota em km")
    tipo_veiculo: str = Field(default="carreta", title="tipo_veiculo", description="Tipo de veiculo")
    tem_retorno_garantido: bool = Field(default=False, title="tem_retorno_garantido", description="Se tem retorno com carga garantido")
    tem_retorno_vazio: bool = Field(default=True, title="tem_retorno_vazio", description="Se ha retorno vazio (para piso ANTT)")
    tipo_carga: str = Field(default="geral", title="tipo_carga", description="Tipo de carga")
    preco_diesel: Optional[float] = Field(default=None, title="preco_diesel", description="Preco do diesel por litro")
    diaria_motorista: Optional[float] = Field(default=None, title="diaria_motorista", description="Diaria do motorista")
    frota_disponivel: bool = Field(default=True, title="frota_disponivel", description="Se a frota esta disponivel")
    
    class Config:
        json_schema_extra = {
            "example": {
                "distancia_km": 364,
                "tipo_veiculo": "truck",
                "tem_retorno_garantido": False,
                "frota_disponivel": True
            }
        }


class PrecificacaoRotaResponse(BaseModel):
    """Resposta de precificacao de rota"""
    success: bool = Field(..., title="success")
    distancia_total_km: float = Field(..., title="distancia_total_km")
    veiculo: str = Field(..., title="veiculo")
    frota_propria: CustoFrotaPropria = Field(..., title="frota_propria")
    spot: PrecificacaoSpot = Field(..., title="spot")
    comparativo: ComparativoFrotaSpot = Field(..., title="comparativo")


# ============================================
# ROTEIRIZAÇÃO COMPLETA (Tudo em uma chamada)
# ============================================

class RoteirizacaoCompletaRequest(BaseModel):
    """Request para roteirização completa: rota + custos + budget + ocupação + avaliação de veículo"""
    paradas: List[Parada] = Field(..., title="paradas", description="Lista de paradas [{'local': 'Endereco completo', 'tipo': 'entrega'}]")
    base: str = Field(..., title="base", description="Base de saída/retorno (endereco completo)")
    veiculo: str = Field(default="carreta", title="veiculo", description="Tipo de veiculo: vuc, toco, truck, carreta, bitrem, rodotrem")
    retornar_base: bool = Field(default=True, title="retornar_base", description="Se deve retornar à base ao final")
    budget: Optional[float] = Field(default=None, title="budget", description="Orçamento máximo disponível em reais")
    tipo_carga: str = Field(default="geral", title="tipo_carga", description="Tipo de carga: geral, fragil, perigosa, refrigerada, granel")
    tem_retorno_garantido: bool = Field(default=False, title="tem_retorno_garantido", description="Se tem retorno com carga garantido")
    hora_saida: str = Field(default="08:00", title="hora_saida", description="Hora de saída (HH:MM)")
    volume_m3: Optional[float] = Field(default=None, title="volume_m3", description="Volume total da carga em m³ (opcional, para cálculo de ocupação)")
    peso_kg: Optional[float] = Field(default=None, title="peso_kg", description="Peso total da carga em kg (opcional, para cálculo de ocupação)")
    restricoes_acesso: Optional[List[str]] = Field(default=None, title="restricoes_acesso", description="Lista de restrições de acesso (ex: ['centro_urbano', 'ruas_estreitas'])")
    
    class Config:
        json_schema_extra = {
            "example": {
                "base": "Barueri SP",
                "paradas": [
                    {"local": "Rua das Flores 100, Campinas SP", "tipo": "entrega"},
                    {"local": "Av Brasil 500, Jundiai SP", "tipo": "entrega"}
                ],
                "veiculo": "truck",
                "retornar_base": True,
                "budget": 300000.0,
                "tipo_carga": "geral",
                "volume_m3": 555.3,
                "peso_kg": 29746.8,
                "restricoes_acesso": ["centro_urbano"]
            }
        }


class ParadaResultado(BaseModel):
    """Parada na sequência otimizada com dados completos"""
    ordem: int = Field(..., title="ordem")
    local: str = Field(..., title="local")
    tipo: str = Field(..., title="tipo")
    distancia_acumulada_km: float = Field(..., title="distancia_acumulada_km")
    tempo_acumulado_min: int = Field(..., title="tempo_acumulado_min")
    horario_chegada: str = Field(..., title="horario_chegada")


class CustosCalculados(BaseModel):
    """Custos calculados para a rota"""
    custo_operacional: float = Field(..., title="custo_operacional", description="Custo operacional total (combustível + motorista + pedágio + etc)")
    piso_antt: float = Field(..., title="piso_antt", description="Piso mínimo ANTT")
    preco_minimo_sugerido: float = Field(..., title="preco_minimo_sugerido", description="Preço mínimo (piso + 15%)")
    preco_ideal_sugerido: float = Field(..., title="preco_ideal_sugerido", description="Preço ideal (piso + 25%)")
    preco_premium_sugerido: float = Field(..., title="preco_premium_sugerido", description="Preço premium (piso + 35%)")
    custo_por_km: float = Field(..., title="custo_por_km")
    detalhes: Optional[dict] = Field(default=None, title="detalhes", description="Detalhamento dos custos")


class AnaliseBudget(BaseModel):
    """Análise do budget vs custos"""
    budget_informado: float = Field(..., title="budget_informado")
    custo_total: float = Field(..., title="custo_total")
    saldo_disponivel: float = Field(..., title="saldo_disponivel")
    percentual_utilizado: float = Field(..., title="percentual_utilizado")
    dentro_budget: bool = Field(..., title="dentro_budget")
    margem_sobre_piso: float = Field(..., title="margem_sobre_piso", description="Margem percentual sobre piso ANTT")


class RoteirizacaoCompletaResponse(BaseModel):
    """Resposta completa de roteirização com custos e análise"""
    success: bool = Field(..., title="success")
    
    # Rota otimizada
    base: str = Field(..., title="base")
    veiculo: str = Field(..., title="veiculo")
    num_paradas: int = Field(..., title="num_paradas")
    distancia_total_km: float = Field(..., title="distancia_total_km")
    tempo_total_min: int = Field(..., title="tempo_total_min")
    tempo_formatado: str = Field(..., title="tempo_formatado", description="Ex: 96h12min")
    sequencia_otimizada: List[ParadaResultado] = Field(..., title="sequencia_otimizada")
    link_google_maps: str = Field(..., title="link_google_maps")
    algoritmo: str = Field(..., title="algoritmo")
    
    # Custos
    custos: CustosCalculados = Field(..., title="custos")
    
    # Análise de budget (se fornecido)
    analise_budget: Optional[AnaliseBudget] = Field(default=None, title="analise_budget")
    
    # Insights
    insights: List[str] = Field(default=[], title="insights", description="Insights e recomendações")
    
    # Texto formatado para exibição
    texto_formatado: str = Field(..., title="texto_formatado", description="Resposta formatada completa")


class RotaMultipla(BaseModel):
    """Definição de uma rota para processamento em lote"""
    nome: str = Field(..., title="nome", description="Nome identificador da rota (ex: 'Rota Nordeste', 'Rota 1')")
    paradas: List[Parada] = Field(..., title="paradas", description="Lista de paradas desta rota")
    base: str = Field(..., title="base", description="Base de saída/retorno para esta rota")
    veiculo: str = Field(default="carreta", title="veiculo", description="Tipo de veículo para esta rota")
    volume_m3: Optional[float] = Field(default=None, title="volume_m3", description="Volume total desta rota em m³")
    peso_kg: Optional[float] = Field(default=None, title="peso_kg", description="Peso total desta rota em kg")
    budget: Optional[float] = Field(default=None, title="budget", description="Budget específico para esta rota (opcional)")
    restricoes_acesso: Optional[List[str]] = Field(default_factory=list, title="restricoes_acesso", description="Restrições de acesso específicas desta rota")


class RoteirizacaoMultiplaRequest(BaseModel):
    """Request para roteirizar múltiplas rotas de uma vez"""
    rotas: List[RotaMultipla] = Field(..., title="rotas", description="Lista de rotas para processar")
    budget_total: Optional[float] = Field(default=None, title="budget_total", description="Budget total para todas as rotas (opcional)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "rotas": [
                    {
                        "nome": "Rota Nordeste",
                        "paradas": [
                            {"local": "Vitória da Conquista, BA", "tipo": "entrega"},
                            {"local": "Salvador, BA", "tipo": "entrega"}
                        ],
                        "base": "Barueri SP",
                        "veiculo": "bitrem",
                        "volume_m3": 140.0,
                        "peso_kg": 7500.0
                    },
                    {
                        "nome": "Rota Sudeste",
                        "paradas": [
                            {"local": "São Paulo, SP", "tipo": "entrega"},
                            {"local": "Campinas, SP", "tipo": "entrega"}
                        ],
                        "base": "Barueri SP",
                        "veiculo": "truck",
                        "volume_m3": 60.0,
                        "peso_kg": 3000.0
                    }
                ],
                "budget_total": 300000.0
            }
        }


class RoteirizacaoMultiplaResponse(BaseModel):
    """Resposta da roteirizacao multipla"""
    success: bool = Field(..., title="success")
    rotas_processadas: List[Dict] = Field(..., title="rotas_processadas", description="Resultado de cada rota processada")
    resumo_total: Dict = Field(..., title="resumo_total", description="Resumo agregado de todas as rotas")
    texto_formatado: str = Field(..., title="texto_formatado", description="Texto formatado completo para exibição")
    error: Optional[str] = Field(default=None, title="error")
