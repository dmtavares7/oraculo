#!/usr/bin/env python3
"""
Módulo de Análise e Visualização
Gera relatórios, gráficos e análises detalhadas
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Optional, Any
from loguru import logger
import json
from datetime import datetime


class DataAnalyzer:
    """Analisa dados e gera visualizações"""
    
    def __init__(self, output_dir: Path, reports_dir: Path):
        self.output_dir = Path(output_dir)
        self.reports_dir = Path(reports_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.reports_dir.mkdir(exist_ok=True)
        
        # Configura matplotlib
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("husl")
    
    def generate_transport_report(
        self,
        results: List[Dict],
        output_file: Optional[Path] = None
    ) -> pd.DataFrame:
        """
        Gera relatório de transporte
        
        Args:
            results: Lista de resultados de transporte
            output_file: Arquivo para salvar relatório (opcional)
        
        Returns:
            DataFrame com dados processados
        """
        if not results:
            logger.warning("Nenhum resultado para gerar relatório")
            return pd.DataFrame()
        
        # Converte para DataFrame
        df = pd.DataFrame(results)
        
        # Seleciona colunas principais
        report_cols = [
            'origem', 'destino', 'distancia_km', 'duracao_minutos',
            'tipo_veiculo', 'tipo_carga', 'custo_total', 'custo_km', 'sobrecarga'
        ]
        
        report_df = df[[col for col in report_cols if col in df.columns]].copy()
        
        # Salva se especificado
        if output_file:
            output_file = Path(output_file)
            if output_file.suffix == '.xlsx':
                report_df.to_excel(output_file, index=False)
            else:
                report_df.to_csv(output_file, index=False)
            logger.info(f"Relatório salvo em: {output_file}")
        
        return report_df
    
    def generate_visualizations(
        self,
        transport_results: Optional[List[Dict]] = None,
        vehicles_results: Optional[List[Dict]] = None,
        benchmarks: Optional[Dict] = None
    ) -> List[Path]:
        """
        Gera visualizações dos dados
        
        Returns:
            Lista de caminhos dos arquivos gerados
        """
        generated_files = []
        
        # Visualizações de transporte
        if transport_results:
            files = self._plot_transport_analysis(transport_results)
            generated_files.extend(files)
        
        # Visualizações de veículos
        if vehicles_results:
            files = self._plot_vehicles_analysis(vehicles_results)
            generated_files.extend(files)
        
        # Visualizações de benchmarks
        if benchmarks:
            files = self._plot_benchmarks(benchmarks)
            generated_files.extend(files)
        
        return generated_files
    
    def _plot_transport_analysis(self, results: List[Dict]) -> List[Path]:
        """Gera gráficos de análise de transporte"""
        files = []
        df = pd.DataFrame(results)
        
        if df.empty:
            return files
        
        # 1. Distribuição de custos
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.hist(df['custo_total'], bins=20, edgecolor='black')
        ax.set_xlabel('Custo Total (R$)')
        ax.set_ylabel('Frequência')
        ax.set_title('Distribuição de Custos de Transporte')
        ax.grid(True, alpha=0.3)
        file_path = self.output_dir / 'distribuicao_custos.png'
        plt.savefig(file_path, dpi=300, bbox_inches='tight')
        plt.close()
        files.append(file_path)
        
        # 2. Custo vs Distância
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.scatter(df['distancia_km'], df['custo_total'], alpha=0.6)
        ax.set_xlabel('Distância (km)')
        ax.set_ylabel('Custo Total (R$)')
        ax.set_title('Custo vs Distância')
        ax.grid(True, alpha=0.3)
        file_path = self.output_dir / 'custo_vs_distancia.png'
        plt.savefig(file_path, dpi=300, bbox_inches='tight')
        plt.close()
        files.append(file_path)
        
        # 3. Custo por tipo de veículo
        if 'tipo_veiculo' in df.columns:
            fig, ax = plt.subplots(figsize=(10, 6))
            df.boxplot(column='custo_total', by='tipo_veiculo', ax=ax)
            ax.set_xlabel('Tipo de Veículo')
            ax.set_ylabel('Custo Total (R$)')
            ax.set_title('Custo por Tipo de Veículo')
            plt.suptitle('')  # Remove título automático
            file_path = self.output_dir / 'custo_por_veiculo.png'
            plt.savefig(file_path, dpi=300, bbox_inches='tight')
            plt.close()
            files.append(file_path)
        
        logger.info(f"Geradas {len(files)} visualizações de transporte")
        return files
    
    def _plot_vehicles_analysis(self, results: List[Dict]) -> List[Path]:
        """Gera gráficos de análise de veículos"""
        files = []
        df = pd.DataFrame(results)
        
        if df.empty:
            return files
        
        # Filtra apenas veículos com valor FIPE
        df_fipe = df[df['valor_fipe'] > 0].copy()
        
        if df_fipe.empty:
            return files
        
        # Distribuição de valores FIPE
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.hist(df_fipe['valor_fipe'], bins=20, edgecolor='black')
        ax.set_xlabel('Valor FIPE (R$)')
        ax.set_ylabel('Frequência')
        ax.set_title('Distribuição de Valores FIPE')
        ax.grid(True, alpha=0.3)
        file_path = self.output_dir / 'distribuicao_fipe.png'
        plt.savefig(file_path, dpi=300, bbox_inches='tight')
        plt.close()
        files.append(file_path)
        
        logger.info(f"Geradas {len(files)} visualizações de veículos")
        return files
    
    def _plot_benchmarks(self, benchmarks: Dict) -> List[Path]:
        """Gera gráficos de benchmarks"""
        files = []
        
        transport_bm = benchmarks.get('transport_benchmarks', {})
        
        if transport_bm and 'por_tipo_veiculo' in transport_bm:
            # Custo médio por tipo de veículo
            vehicle_stats = transport_bm['por_tipo_veiculo']
            
            tipos = list(vehicle_stats.keys())
            custos = [vehicle_stats[t]['custo_medio'] for t in tipos]
            
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.bar(tipos, custos, color='steelblue', edgecolor='black')
            ax.set_xlabel('Tipo de Veículo')
            ax.set_ylabel('Custo Médio (R$)')
            ax.set_title('Custo Médio por Tipo de Veículo')
            ax.grid(True, alpha=0.3, axis='y')
            plt.xticks(rotation=45, ha='right')
            file_path = self.output_dir / 'benchmark_veiculos.png'
            plt.savefig(file_path, dpi=300, bbox_inches='tight')
            plt.close()
            files.append(file_path)
        
        logger.info(f"Geradas {len(files)} visualizações de benchmarks")
        return files
    
    def generate_summary_report(
        self,
        all_results: Dict[str, Any],
        output_file: Optional[Path] = None
    ) -> str:
        """
        Gera relatório resumo em texto
        
        Args:
            all_results: Todos os resultados do processamento
            output_file: Arquivo para salvar (opcional)
        
        Returns:
            String com relatório
        """
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("RELATÓRIO DE ANÁLISE DE LOGÍSTICA E TRANSPORTE")
        report_lines.append("=" * 80)
        report_lines.append(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        report_lines.append("")
        
        # Resumo de dados
        data_summary = all_results.get('data_summary', {})
        report_lines.append("📊 RESUMO DE DADOS")
        report_lines.append("-" * 80)
        report_lines.append(f"Registros de Transporte: {data_summary.get('transporte_registros', 0)}")
        report_lines.append(f"Registros de Veículos: {data_summary.get('veiculos_registros', 0)}")
        report_lines.append(f"Registros de Entregas: {data_summary.get('entregas_registros', 0)}")
        report_lines.append("")
        
        # Benchmarks
        benchmarks = all_results.get('benchmarks', {}).get('benchmarks', {})
        
        if benchmarks.get('transport_benchmarks'):
            tb = benchmarks['transport_benchmarks']
            report_lines.append("🚚 BENCHMARKS DE TRANSPORTE")
            report_lines.append("-" * 80)
            report_lines.append(f"Total de Rotas: {tb.get('total_rotas', 0)}")
            report_lines.append(f"Distância Total: {tb.get('distancia_total_km', 0):.2f} km")
            report_lines.append(f"Distância Média: {tb.get('distancia_media_km', 0):.2f} km")
            report_lines.append(f"Custo Total: R$ {tb.get('custo_total', 0):.2f}")
            report_lines.append(f"Custo Médio: R$ {tb.get('custo_medio', 0):.2f}")
            report_lines.append(f"Custo Médio por km: R$ {tb.get('custo_medio_km', 0):.2f}")
            report_lines.append(f"Duração Total: {tb.get('duracao_total_minutos', 0):.0f} minutos")
            report_lines.append(f"Rotas com Sobrecarga: {tb.get('rotas_com_sobrecarga', 0)}")
            report_lines.append("")
        
        # Recomendações
        recommendations = benchmarks.get('recommendations', [])
        if recommendations:
            report_lines.append("💡 RECOMENDAÇÕES")
            report_lines.append("-" * 80)
            for rec in recommendations:
                report_lines.append(f"• {rec.get('mensagem', '')}")
            report_lines.append("")
        
        report_text = "\n".join(report_lines)
        
        if output_file:
            output_file = Path(output_file)
            output_file.write_text(report_text, encoding='utf-8')
            logger.info(f"Relatório resumo salvo em: {output_file}")
        
        return report_text
