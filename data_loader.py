#!/usr/bin/env python3
"""
Módulo para carregar dados de planilhas
Suporta Excel (.xlsx, .xls) e CSV
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Any
from loguru import logger
import json


class DataLoader:
    """Carrega e valida dados de planilhas"""
    
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
    
    def load_transport_data(self, file_path: Optional[Path] = None) -> pd.DataFrame:
        """
        Carrega dados de transporte
        Espera colunas: origem, destino, tipo_carga, peso, volume, etc.
        """
        if file_path is None:
            file_path = self.data_dir / "transporte.xlsx"
        
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.warning(f"Arquivo não encontrado: {file_path}")
            return pd.DataFrame()
        
        try:
            df = pd.read_excel(file_path) if file_path.suffix in ['.xlsx', '.xls'] else pd.read_csv(file_path)
            logger.info(f"Carregados {len(df)} registros de transporte de {file_path}")
            return df
        except Exception as e:
            logger.error(f"Erro ao carregar dados de transporte: {e}")
            return pd.DataFrame()
    
    def load_vehicles_data(self, file_path: Optional[Path] = None) -> pd.DataFrame:
        """
        Carrega dados de veículos
        Espera colunas: marca, modelo, ano, placa, tipo, etc.
        """
        if file_path is None:
            file_path = self.data_dir / "veiculos.xlsx"
        
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.warning(f"Arquivo não encontrado: {file_path}")
            return pd.DataFrame()
        
        try:
            df = pd.read_excel(file_path) if file_path.suffix in ['.xlsx', '.xls'] else pd.read_csv(file_path)
            logger.info(f"Carregados {len(df)} registros de veículos de {file_path}")
            return df
        except Exception as e:
            logger.error(f"Erro ao carregar dados de veículos: {e}")
            return pd.DataFrame()
    
    def load_deliveries_data(self, file_path: Optional[Path] = None) -> pd.DataFrame:
        """
        Carrega dados de entregas
        Espera colunas: origem, destino, data_entrega, cliente, valor, etc.
        """
        if file_path is None:
            file_path = self.data_dir / "entregas.xlsx"
        
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.warning(f"Arquivo não encontrado: {file_path}")
            return pd.DataFrame()
        
        try:
            df = pd.read_excel(file_path) if file_path.suffix in ['.xlsx', '.xls'] else pd.read_csv(file_path)
            logger.info(f"Carregados {len(df)} registros de entregas de {file_path}")
            return df
        except Exception as e:
            logger.error(f"Erro ao carregar dados de entregas: {e}")
            return pd.DataFrame()
    
    def load_all(self) -> Dict[str, pd.DataFrame]:
        """Carrega todos os dados disponíveis"""
        return {
            'transporte': self.load_transport_data(),
            'veiculos': self.load_vehicles_data(),
            'entregas': self.load_deliveries_data()
        }
    
    def validate_transport_data(self, df: pd.DataFrame) -> tuple[bool, List[str]]:
        """Valida dados de transporte"""
        errors = []
        required_cols = ['origem', 'destino']
        
        if df.empty:
            errors.append("DataFrame vazio")
            return False, errors
        
        for col in required_cols:
            if col not in df.columns:
                errors.append(f"Coluna obrigatória ausente: {col}")
        
        return len(errors) == 0, errors
    
    def validate_vehicles_data(self, df: pd.DataFrame) -> tuple[bool, List[str]]:
        """Valida dados de veículos"""
        errors = []
        required_cols = ['marca', 'modelo', 'ano']
        
        if df.empty:
            errors.append("DataFrame vazio")
            return False, errors
        
        for col in required_cols:
            if col not in df.columns:
                errors.append(f"Coluna obrigatória ausente: {col}")
        
        return len(errors) == 0, errors
    
    def validate_deliveries_data(self, df: pd.DataFrame) -> tuple[bool, List[str]]:
        """Valida dados de entregas"""
        errors = []
        required_cols = ['origem', 'destino']
        
        if df.empty:
            errors.append("DataFrame vazio")
            return False, errors
        
        for col in required_cols:
            if col not in df.columns:
                errors.append(f"Coluna obrigatória ausente: {col}")
        
        return len(errors) == 0, errors
