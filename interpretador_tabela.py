#!/usr/bin/env python3
"""
Módulo de Interpretação de Tabelas
Extrai automaticamente TODOS os pontos de entrega de tabelas/arquivos
"""

import re
from typing import Dict, List, Optional, Any
from loguru import logger


class InterpretadorTabela:
    """Interpreta tabelas e extrai pontos de entrega automaticamente"""
    
    def __init__(self):
        logger.info("InterpretadorTabela inicializado")
    
    def interpretar_tabela(
        self,
        dados_tabela: Any,  # Pode ser string, dict, list, ou referência a arquivo
        colunas_endereco: Optional[List[str]] = None,  # Nomes possíveis de colunas (ex: ["Cidade", "Agente de Distribuição"])
        coluna_rua: Optional[str] = None,
        coluna_numero: Optional[str] = None,
        coluna_cidade: Optional[str] = None,
        coluna_uf: Optional[str] = None,
        remover_duplicatas: bool = True
    ) -> Dict:
        """
        Interpreta tabela e extrai TODOS os pontos de entrega
        
        Args:
            dados_tabela: Dados da tabela (string markdown, JSON, dict, list)
            colunas_endereco: Nomes possíveis de colunas que contêm endereço/cidade
            coluna_rua: Nome da coluna com rua (opcional)
            coluna_numero: Nome da coluna com número (opcional)
            coluna_cidade: Nome da coluna com cidade (opcional)
            coluna_uf: Nome da coluna com UF (opcional)
            remover_duplicatas: Se deve remover endereços duplicados
        
        Returns:
            Dict com lista de paradas extraídas e estatísticas
        """
        try:
            # Normaliza entrada
            if isinstance(dados_tabela, str):
                # Tenta parsear como markdown table ou JSON
                paradas = self._extrair_de_string(dados_tabela, colunas_endereco, coluna_rua, coluna_numero, coluna_cidade, coluna_uf)
            elif isinstance(dados_tabela, list):
                paradas = self._extrair_de_lista(dados_tabela, colunas_endereco, coluna_rua, coluna_numero, coluna_cidade, coluna_uf)
            elif isinstance(dados_tabela, dict):
                paradas = self._extrair_de_dict(dados_tabela, colunas_endereco, coluna_rua, coluna_numero, coluna_cidade, coluna_uf)
            else:
                return {
                    'success': False,
                    'error': f'Tipo de dados não suportado: {type(dados_tabela)}'
                }
            
            # Remove duplicatas se solicitado
            if remover_duplicatas:
                paradas_unicas = []
                enderecos_vistos = set()
                for parada in paradas:
                    endereco_key = parada.get('local', '').lower().strip()
                    if endereco_key and endereco_key not in enderecos_vistos:
                        paradas_unicas.append(parada)
                        enderecos_vistos.add(endereco_key)
                paradas = paradas_unicas
            
            logger.info(f"Extraídos {len(paradas)} pontos de entrega da tabela")
            
            return {
                'success': True,
                'paradas': paradas,
                'total_extraido': len(paradas),
                'duplicatas_removidas': len(paradas) if remover_duplicatas else 0
            }
            
        except Exception as e:
            logger.error(f"Erro ao interpretar tabela: {e}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }
    
    def _extrair_de_string(
        self,
        texto: str,
        colunas_endereco: Optional[List[str]],
        coluna_rua: Optional[str],
        coluna_numero: Optional[str],
        coluna_cidade: Optional[str],
        coluna_uf: Optional[str]
    ) -> List[Dict]:
        """Extrai pontos de string (markdown table, CSV, etc)"""
        paradas = []
        
        # Tenta detectar formato markdown table
        linhas = texto.split('\n')
        headers = None
        header_idx = None
        
        # Procura cabeçalho
        for i, linha in enumerate(linhas):
            if '|' in linha and not linha.strip().startswith('|---'):
                # Possível cabeçalho
                headers = [h.strip() for h in linha.split('|') if h.strip()]
                header_idx = i
                break
        
        if headers:
            # Processa linhas após cabeçalho
            for linha in linhas[header_idx + 1:]:
                # Ignora linhas de separador (|---|)
                if linha.strip().startswith('|---') or linha.strip().startswith('| ---'):
                    continue
                
                if '|' in linha and linha.strip():
                    # Extrai valores (remove espaços e trata células vazias)
                    valores = [v.strip() for v in linha.split('|')]
                    # Remove primeiro e último se vazios (markdown table tem | no início e fim)
                    if valores and not valores[0]:
                        valores = valores[1:]
                    if valores and not valores[-1]:
                        valores = valores[:-1]
                    
                    # Se tem valores suficientes, processa (permite menos valores que headers se alguns campos são opcionais)
                    if valores and len(valores) >= 2:  # Mínimo: cidade e UF
                        parada = self._montar_parada_de_linha(
                            headers, valores, coluna_rua, coluna_numero, coluna_cidade, coluna_uf, colunas_endereco
                        )
                        if parada and parada.get('local'):
                            paradas.append(parada)
                        elif valores:  # Log para debug
                            logger.debug(f"Linha ignorada (sem endereço válido): {valores}")
        else:
            # Tenta extrair padrões de endereço do texto
            # Procura padrões como "Cidade, UF" ou "Rua, Cidade, UF"
            padrao_endereco = r'([A-ZÁÉÍÓÚÇ][a-záéíóúç]+(?:\s+[A-ZÁÉÍÓÚÇ][a-záéíóúç]+)*)\s*,\s*([A-Z]{2})'
            matches = re.findall(padrao_endereco, texto)
            for cidade, uf in matches:
                paradas.append({
                    'local': f"{cidade}, {uf}",
                    'tipo': 'entrega'
                })
        
        return paradas
    
    def _extrair_de_lista(
        self,
        lista: List[Any],
        colunas_endereco: Optional[List[str]],
        coluna_rua: Optional[str],
        coluna_numero: Optional[str],
        coluna_cidade: Optional[str],
        coluna_uf: Optional[str]
    ) -> List[Dict]:
        """Extrai pontos de lista (lista de dicts ou lista de strings)"""
        paradas = []
        
        for item in lista:
            if isinstance(item, dict):
                parada = self._montar_parada_de_dict(
                    item, coluna_rua, coluna_numero, coluna_cidade, coluna_uf, colunas_endereco
                )
                if parada:
                    paradas.append(parada)
            elif isinstance(item, str):
                # String direta - tenta extrair endereço
                if ',' in item and len(item.split(',')) >= 2:
                    paradas.append({
                        'local': item.strip(),
                        'tipo': 'entrega'
                    })
        
        return paradas
    
    def _extrair_de_dict(
        self,
        dados: Dict,
        colunas_endereco: Optional[List[str]],
        coluna_rua: Optional[str],
        coluna_numero: Optional[str],
        coluna_cidade: Optional[str],
        coluna_uf: Optional[str]
    ) -> List[Dict]:
        """Extrai pontos de dict (pode ter chave 'paradas', 'dados', 'tabela', etc)"""
        # Procura chaves comuns
        for chave in ['paradas', 'dados', 'tabela', 'pontos', 'entregas', 'locais']:
            if chave in dados:
                return self._extrair_de_lista(dados[chave], colunas_endereco, coluna_rua, coluna_numero, coluna_cidade, coluna_uf)
        
        # Se não encontrou, trata como linha única
        parada = self._montar_parada_de_dict(dados, coluna_rua, coluna_numero, coluna_cidade, coluna_uf, colunas_endereco)
        return [parada] if parada else []
    
    def _montar_parada_de_linha(
        self,
        headers: List[str],
        valores: List[str],
        coluna_rua: Optional[str],
        coluna_numero: Optional[str],
        coluna_cidade: Optional[str],
        coluna_uf: Optional[str],
        colunas_endereco: Optional[List[str]]
    ) -> Optional[Dict]:
        """Monta parada a partir de linha de tabela"""
        # Cria dict header -> valor
        linha_dict = {headers[i]: valores[i] for i in range(min(len(headers), len(valores)))}
        
        return self._montar_parada_de_dict(linha_dict, coluna_rua, coluna_numero, coluna_cidade, coluna_uf, colunas_endereco)
    
    def _montar_parada_de_dict(
        self,
        linha: Dict[str, Any],
        coluna_rua: Optional[str],
        coluna_numero: Optional[str],
        coluna_cidade: Optional[str],
        coluna_uf: Optional[str],
        colunas_endereco: Optional[List[str]]
    ) -> Optional[Dict]:
        """Monta parada a partir de dict/linha"""
        # Normaliza chaves (case insensitive) - mantém valores mesmo se vazios para debug
        linha_lower = {k.lower().strip(): (str(v).strip() if v else '') for k, v in linha.items()}
        
        # Extrai componentes do endereço
        rua = None
        numero = None
        cidade = None
        uf = None
        
        # Procura rua
        if coluna_rua:
            rua = self._buscar_valor(linha_lower, coluna_rua)
        else:
            for chave in ['rua', 'logradouro', 'endereco', 'endereço', 'street', 'address']:
                if chave in linha_lower:
                    valor = str(linha_lower[chave]).strip()
                    if valor and valor.upper() != 'S/N':
                        rua = valor
                        break
        
        # Procura número
        if coluna_numero:
            numero = self._buscar_valor(linha_lower, coluna_numero)
        else:
            for chave in ['numero', 'número', 'num', 'nº', 'n', 'number', 'código postal']:
                if chave in linha_lower:
                    valor = str(linha_lower[chave]).strip()
                    if valor and valor.upper() != 'S/N':
                        numero = valor
                        break
        
        # Procura cidade
        if coluna_cidade:
            cidade = self._buscar_valor(linha_lower, coluna_cidade)
        else:
            # Tenta colunas conhecidas
            for chave in ['cidade', 'city', 'municipio', 'município', 'local', 'agente de distribuição', 'agente']:
                if chave in linha_lower:
                    valor = str(linha_lower[chave]).strip()
                    if valor:
                        cidade = valor
                        break
            
            # Se não encontrou e tem colunas_endereco, tenta elas
            if not cidade and colunas_endereco:
                for col in colunas_endereco:
                    cidade = self._buscar_valor(linha_lower, col)
                    if cidade:
                        break
        
        # Procura UF
        if coluna_uf:
            uf = self._buscar_valor(linha_lower, coluna_uf)
        else:
            for chave in ['uf', 'estado', 'state', 'regiao', 'região']:
                if chave in linha_lower:
                    valor = str(linha_lower[chave]).strip()
                    if valor and len(valor) == 2:  # UF deve ter 2 caracteres
                        uf = valor.upper()
                        break
        
        # Monta endereço completo - ACEITA mesmo sem rua/número se tem cidade+UF
        endereco_completo = self._montar_endereco_completo(rua, numero, cidade, uf)
        
        if not endereco_completo:
            logger.debug(f"Linha ignorada (sem endereço válido): {linha_lower}")
            return None
        
        return {
            'local': endereco_completo,
            'tipo': linha_lower.get('tipo', 'entrega') or 'entrega',
            'peso_kg': self._extrair_numero(linha_lower.get('peso', linha_lower.get('peso_kg'))),
            'volume_m3': self._extrair_numero(linha_lower.get('volume', linha_lower.get('volume_m3')))
        }
    
    def _buscar_valor(self, linha_lower: Dict[str, Any], chave: str) -> Optional[str]:
        """Busca valor case-insensitive"""
        chave_lower = chave.lower().strip()
        for k, v in linha_lower.items():
            if k == chave_lower or k.replace('_', ' ').replace('-', ' ') == chave_lower:
                if v:
                    return str(v).strip()
        return None
    
    def _montar_endereco_completo(
        self,
        rua: Optional[str],
        numero: Optional[str],
        cidade: Optional[str],
        uf: Optional[str]
    ) -> Optional[str]:
        """Monta endereço completo priorizando precisão - ACEITA cidade+UF mínimo"""
        # Remove None e strings vazias
        componentes = [c for c in [rua, numero, cidade, uf] if c and str(c).strip() and str(c).strip().upper() != 'S/N']
        
        if not componentes:
            return None
        
        # Mínimo aceito: cidade + UF (para geocodificação funcionar)
        if not cidade or not uf:
            # Se não tem cidade+UF, não é válido
            return None
        
        # Se tem rua e número, monta "Rua Nº, Cidade, UF"
        if rua and numero:
            return f"{rua} {numero}, {cidade}, {uf}"
        
        # Se tem rua sem número
        if rua:
            return f"{rua}, {cidade}, {uf}"
        
        # Se só tem cidade e UF (mínimo aceito)
        if cidade and uf:
            return f"{cidade}, {uf}"
        
        return None
    
    def _extrair_numero(self, valor: Any) -> Optional[float]:
        """Extrai número de string ou valor"""
        if valor is None:
            return None
        
        if isinstance(valor, (int, float)):
            return float(valor)
        
        if isinstance(valor, str):
            # Remove caracteres não numéricos exceto ponto e vírgula
            valor_limpo = re.sub(r'[^\d,.]', '', valor.replace(',', '.'))
            try:
                return float(valor_limpo)
            except:
                return None
        
        return None

