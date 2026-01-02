#!/usr/bin/env python3
"""
Scraper da Calculadora Oficial de Frete ANTT
Faz scraping do site oficial para obter valores reais do piso mínimo
"""

import requests
from bs4 import BeautifulSoup
import re
import time
from typing import Dict, Optional
from loguru import logger
from cachetools import TTLCache
from datetime import datetime, timedelta


class ANTTOfficialScraper:
    """
    Classe para fazer scraping da calculadora oficial de frete da ANTT
    https://calculadorafrete.antt.gov.br/
    """
    
    BASE_URL = "https://calculadorafrete.antt.gov.br"
    
    # Mapeamento de tipos de carga da calculadora oficial
    TIPOS_CARGA_ANTT = {
        "Carga Geral": "5",
        "Carga Granel Pressurizada": "12",
        "Conteinerizada": "4",
        "Frigorificada ou Aquecida": "3",
        "Granel líquido": "2",
        "Granel sólido": "1",
        "Neogranel": "6",
        "Perigosa (carga geral)": "11",
        "Perigosa (conteinerizada)": "10",
        "Perigosa (Frigorificada ou Aquecida)": "9",
        "Perigosa (granel líquido)": "8",
        "Perigosa (granel sólido)": "7"
    }
    
    # Mapeamento de tipos de carga do projeto para tipos da calculadora oficial
    MAPEAMENTO_CARGA = {
        'geral': 'Carga Geral',
        'fragil': 'Carga Geral',  # Fragil usa carga geral
        'perigosa': 'Perigosa (carga geral)',
        'refrigerada': 'Frigorificada ou Aquecida',
        'granel': 'Granel sólido',
        'granel_liquido': 'Granel líquido',
        'conteinerizada': 'Conteinerizada'
    }
    
    def __init__(self, cache_ttl: int = 3600, rate_limit_delay: float = 0.5):
        """
        Inicializa o scraper
        
        Args:
            cache_ttl: TTL do cache em segundos (padrão: 1 hora)
            rate_limit_delay: Delay entre requisições em segundos (padrão: 0.5s)
        """
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.cache = TTLCache(maxsize=500, ttl=cache_ttl)
        self.rate_limit_delay = rate_limit_delay
        self.last_request_time = None
        self.request_count = 0
        self.request_window_start = datetime.now()
        self.max_requests_per_minute = 20  # Limite conservador para evitar bloqueios
        logger.info("ANTT Official Scraper inicializado")
    
    def _rate_limit_check(self):
        """
        Verifica e aplica rate limiting para evitar bloqueios
        """
        now = datetime.now()
        
        # Reseta contador se passou 1 minuto
        if (now - self.request_window_start).total_seconds() >= 60:
            self.request_count = 0
            self.request_window_start = now
        
        # Se atingiu o limite, espera até o próximo minuto
        if self.request_count >= self.max_requests_per_minute:
            wait_time = 60 - (now - self.request_window_start).total_seconds()
            if wait_time > 0:
                logger.warning(f"Rate limit atingido. Aguardando {wait_time:.1f}s...")
                time.sleep(wait_time)
                self.request_count = 0
                self.request_window_start = datetime.now()
        
        # Delay mínimo entre requisições
        if self.last_request_time:
            elapsed = (now - self.last_request_time).total_seconds()
            if elapsed < self.rate_limit_delay:
                time.sleep(self.rate_limit_delay - elapsed)
        
        self.last_request_time = datetime.now()
        self.request_count += 1
    
    def _obter_token(self) -> str:
        """
        Obtém o token de verificação CSRF da página inicial
        
        Returns:
            Token CSRF
        """
        try:
            response = self.session.get(self.BASE_URL, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            token_input = soup.find('input', {'name': '__RequestVerificationToken'})
            
            if not token_input:
                raise ValueError("Token de verificação não encontrado")
            
            return token_input.get('value', '')
        except Exception as e:
            logger.error(f"Erro ao obter token CSRF: {e}")
            raise
    
    def _normalizar_tipo_carga(self, tipo_carga: str) -> str:
        """
        Normaliza tipo de carga do projeto para tipo da calculadora oficial
        
        Args:
            tipo_carga: Tipo de carga do projeto (geral, fragil, perigosa, etc.)
        
        Returns:
            Tipo de carga da calculadora oficial
        """
        tipo_lower = tipo_carga.lower().strip()
        return self.MAPEAMENTO_CARGA.get(tipo_lower, 'Carga Geral')
    
    def calcular_piso_oficial(
        self,
        distancia_km: float,
        numero_eixos: int,
        tipo_carga: str = 'geral',
        retorno_vazio: bool = True,
        composicao_veicular: bool = False,
        alto_desempenho: bool = False
    ) -> Dict:
        """
        Calcula piso mínimo ANTT usando a calculadora oficial (scraping)
        
        Args:
            distancia_km: Distância em quilômetros (1 a 99999)
            numero_eixos: Número de eixos (2, 3, 4, 5, 6, 7 ou 9)
            tipo_carga: Tipo de carga (geral, fragil, perigosa, refrigerada, granel, etc.)
            retorno_vazio: Se há retorno vazio (padrão: True)
            composicao_veicular: Se é composição veicular (padrão: False)
            alto_desempenho: Se é alto desempenho (padrão: False)
        
        Returns:
            Dict com resultado do cálculo oficial
        """
        # Validações
        eixos_validos = [2, 3, 4, 5, 6, 7, 9]
        if numero_eixos not in eixos_validos:
            return {
                'success': False,
                'error': f"Número de eixos inválido. Opções: {eixos_validos}"
            }
        
        if not (1 <= distancia_km <= 99999):
            return {
                'success': False,
                'error': "Distância deve estar entre 1 e 99999 km"
            }
        
        # Verifica cache
        cache_key = f"{distancia_km}|{numero_eixos}|{tipo_carga}|{retorno_vazio}|{composicao_veicular}|{alto_desempenho}"
        if cache_key in self.cache:
            logger.debug("Cache hit para cálculo ANTT oficial")
            return self.cache[cache_key]
        
        try:
            # Rate limiting: verifica se precisa esperar
            self._rate_limit_check()
            
            # Normaliza tipo de carga
            tipo_carga_oficial = self._normalizar_tipo_carga(tipo_carga)
            
            if tipo_carga_oficial not in self.TIPOS_CARGA_ANTT:
                return {
                    'success': False,
                    'error': f"Tipo de carga inválido: {tipo_carga}"
                }
            
            # Obtém token CSRF (com rate limiting)
            self._rate_limit_check()
            token = self._obter_token()
            
            # Prepara dados do formulário
            form_data = {
                '__RequestVerificationToken': token,
                'Filtro.IdTipoCarga': self.TIPOS_CARGA_ANTT[tipo_carga_oficial],
                'Filtro.NumeroEixos': str(numero_eixos),
                'Filtro.Distancia': str(int(distancia_km)),
                'Filtro.CargaLotacao': 'true' if composicao_veicular else 'false',
                'Filtro.AltoDesempenho': 'true' if alto_desempenho else 'false',
                'Filtro.RetornoVazio': 'true' if retorno_vazio else 'false',
            }
            
            # Faz requisição POST
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Referer': self.BASE_URL,
                'Origin': self.BASE_URL,
            }
            
            # Rate limiting antes da requisição
            self._rate_limit_check()
            
            response = self.session.post(
                f"{self.BASE_URL}/?Length=4",
                data=form_data,
                headers=headers,
                timeout=15
            )
            
            # Verifica se foi bloqueado (429 Too Many Requests)
            if response.status_code == 429:
                logger.warning("Rate limit atingido na calculadora ANTT (HTTP 429). Retornando erro para usar fallback.")
                return {
                    'success': False,
                    'error': 'Bloqueio por excesso de requisições da ANTT (rate limit). Usando tabelas oficiais como fallback.',
                    'rate_limit': True
                }
            
            response.raise_for_status()
            
            # Parseia resposta
            resultado = self._parsear_resposta(response.text, distancia_km, numero_eixos, retorno_vazio)
            
            # Salva no cache
            self.cache[cache_key] = resultado
            
            logger.info(f"Piso ANTT oficial calculado: R$ {resultado.get('piso_minimo', 0):.2f} para {distancia_km} km")
            
            return resultado
            
        except requests.RequestException as e:
            logger.warning(f"Erro na requisição para calculadora ANTT (usando fallback): {e}")
            # Retorna None para que o fallback seja usado
            return None
        except Exception as e:
            logger.error(f"Erro ao calcular piso ANTT oficial: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    def _parsear_resposta(self, html: str, distancia_km: float, numero_eixos: int, retorno_vazio: bool) -> Dict:
        """
        Extrai os dados do resultado do cálculo do HTML
        
        Args:
            html: HTML da resposta
            distancia_km: Distância informada
            numero_eixos: Número de eixos informado
            retorno_vazio: Se tem retorno vazio
        
        Returns:
            Dict com dados extraídos
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        resultado = {
            'success': False,
            'piso_minimo': None,
            'distancia_km': distancia_km,
            'numero_eixos': numero_eixos,
            'retorno_vazio': retorno_vazio,
            'coeficientes': {
                'ccd': None,
                'cc': None
            },
            'valor_ida': None,
            'valor_retorno_vazio': None,
            'operacao_transporte': None
        }
        
        try:
            # Extrair valor final
            valor_div = soup.find('div', class_='valorFrete')
            if valor_div:
                valor_texto = valor_div.get_text(strip=True)
                # Extrair número do valor (ex: "R$ 991,12" -> 991.12)
                valor_match = re.search(r'R\$\s*([\d.,]+)', valor_texto)
                if valor_match:
                    valor_str = valor_match.group(1).replace('.', '').replace(',', '.')
                    resultado['piso_minimo'] = float(valor_str)
                    resultado['success'] = True
            
            # Extrair informações da tabela
            tabela_div = soup.find('div', id='tabela')
            if tabela_div:
                texto = tabela_div.get_text()
                
                # Operação de Transporte
                op_match = re.search(r'Operação de Transporte:.*?Tabela\s+([^:]+)', texto, re.DOTALL)
                if op_match:
                    resultado['operacao_transporte'] = op_match.group(1).strip()
                
                # Distância (confirma)
                dist_match = re.search(r'Distância:\s*(\d+)\s*Km', texto)
                if dist_match:
                    resultado['distancia_km'] = int(dist_match.group(1))
                
                # CCD (Coeficiente de custo de deslocamento)
                ccd_match = re.search(r'CCD\):\s*([\d.,]+)', texto)
                if ccd_match:
                    ccd_str = ccd_match.group(1).replace('.', '').replace(',', '.')
                    resultado['coeficientes']['ccd'] = float(ccd_str)
                
                # CC (Coeficiente de custo de carga e descarga)
                cc_match = re.search(r'CC\):\s*([\d.,]+)', texto)
                if cc_match:
                    cc_str = cc_match.group(1).replace('.', '').replace(',', '.')
                    resultado['coeficientes']['cc'] = float(cc_str)
                
                # Valor de ida
                ida_match = re.search(r'Valor de ida.*?:\s*([\d.,]+)', texto)
                if ida_match:
                    ida_str = ida_match.group(1).replace('.', '').replace(',', '.')
                    resultado['valor_ida'] = float(ida_str)
                
                # Valor do retorno vazio
                retorno_match = re.search(r'retorno vazio.*?:\s*([\d.,]+)', texto, re.IGNORECASE)
                if retorno_match:
                    retorno_str = retorno_match.group(1).replace('.', '').replace(',', '.')
                    resultado['valor_retorno_vazio'] = float(retorno_str)
            
        except Exception as e:
            logger.warning(f"Erro ao parsear resposta HTML: {e}")
            # Se conseguiu extrair o valor final, ainda é sucesso
            if resultado.get('piso_minimo') is not None:
                resultado['success'] = True
        
        return resultado

