#!/usr/bin/env python3
"""
Módulo de Avaliação de Veículos e Ocupação
Avalia tipo de veículo adequado baseado em volume, peso e restrições de acesso
"""

from typing import Dict, List, Optional, Tuple
from loguru import logger
from custo_operacional import PARAMETROS_VEICULOS, ParametrosVeiculo


class AvaliadorVeiculo:
    """Avalia tipo de veículo adequado para uma operação"""
    
    def __init__(self):
        logger.info("AvaliadorVeiculo inicializado")
    
    def calcular_taxa_ocupacao(
        self,
        volume_m3: float,
        peso_kg: float,
        tipo_veiculo: str,
        fator_ocupacao: float = 0.85  # Fator de ocupação/amarração (padrão 85%)
    ) -> Dict:
        """
        Calcula taxa de ocupação do veículo
        
        Args:
            volume_m3: Volume total da carga em m³
            peso_kg: Peso total da carga em kg
            tipo_veiculo: Tipo de veículo
            fator_ocupacao: Fator de ocupação (0.85 = 85% de ocupação útil)
        
        Returns:
            Dict com taxa de ocupação, viabilidade, etc.
        """
        veiculo = PARAMETROS_VEICULOS.get(tipo_veiculo.lower(), PARAMETROS_VEICULOS['truck'])
        
        capacidade_volume = veiculo.capacidade_m3 * fator_ocupacao
        capacidade_peso = veiculo.capacidade_kg
        
        # Taxa de ocupação por volume
        taxa_ocupacao_volume = (volume_m3 / capacidade_volume * 100) if capacidade_volume > 0 else 0
        
        # Taxa de ocupação por peso
        taxa_ocupacao_peso = (peso_kg / capacidade_peso * 100) if capacidade_peso > 0 else 0
        
        # Determina limitante (volume ou peso)
        limitante = "volume" if taxa_ocupacao_volume > taxa_ocupacao_peso else "peso"
        taxa_ocupacao_principal = max(taxa_ocupacao_volume, taxa_ocupacao_peso)
        
        # Viabilidade
        viavel = taxa_ocupacao_principal <= 100
        margem_seguranca = 100 - taxa_ocupacao_principal
        
        # Status
        if taxa_ocupacao_principal > 100:
            status = "EXCEDE_CAPACIDADE"
            emoji = "🔴"
            mensagem = f"Capacidade EXCEDIDA em {taxa_ocupacao_principal - 100:.1f}% (limitante: {limitante})"
        elif taxa_ocupacao_principal > 90:
            status = "APERTADO"
            emoji = "🟡"
            mensagem = f"Ocupação alta: {taxa_ocupacao_principal:.1f}% (limitante: {limitante})"
        elif taxa_ocupacao_principal > 70:
            status = "OTIMO"
            emoji = "🟢"
            mensagem = f"Ocupação ideal: {taxa_ocupacao_principal:.1f}% (limitante: {limitante})"
        else:
            status = "SUBUTILIZADO"
            emoji = "🔵"
            mensagem = f"Ocupação baixa: {taxa_ocupacao_principal:.1f}% - considere veículo menor (limitante: {limitante})"
        
        return {
            'tipo_veiculo': tipo_veiculo,
            'volume_m3': round(volume_m3, 2),
            'peso_kg': round(peso_kg, 2),
            'capacidade_volume_m3': round(capacidade_volume, 2),
            'capacidade_peso_kg': capacidade_peso,
            'taxa_ocupacao_volume': round(taxa_ocupacao_volume, 2),
            'taxa_ocupacao_peso': round(taxa_ocupacao_peso, 2),
            'taxa_ocupacao_principal': round(taxa_ocupacao_principal, 2),
            'limitante': limitante,
            'viavel': viavel,
            'margem_seguranca': round(margem_seguranca, 2),
            'status': status,
            'emoji': emoji,
            'mensagem': mensagem,
            'fator_ocupacao_usado': fator_ocupacao
        }
    
    def avaliar_tipo_veiculo(
        self,
        volume_m3: float,
        peso_kg: float,
        restricoes_acesso: Optional[List[str]] = None,
        preferencia: Optional[str] = None
    ) -> Dict:
        """
        Avalia qual tipo de veículo é mais adequado
        
        Args:
            volume_m3: Volume total da carga em m³
            peso_kg: Peso total da carga em kg
            restricoes_acesso: Lista de restrições (ex: ["centro_urbano", "ruas_estreitas"])
            preferencia: Tipo de veículo preferido (opcional)
        
        Returns:
            Dict com veículos recomendados, ordenados por adequação
        """
        restricoes = restricoes_acesso or []
        
        # Avalia cada tipo de veículo
        avaliacoes = []
        
        for tipo, veiculo in PARAMETROS_VEICULOS.items():
            # Pula aliases
            if tipo in ['bitruck', 'utilitario']:
                continue
            
            # Verifica se atende restrições de acesso
            atende_restricoes = True
            restricoes_veiculo = veiculo.restricoes_acesso
            
            # Se há restrições de acesso e o veículo tem essas restrições, não é adequado
            for restricao in restricoes:
                if restricao in restricoes_veiculo:
                    atende_restricoes = False
                    break
            
            if not atende_restricoes:
                continue
            
            # Calcula ocupação
            ocupacao = self.calcular_taxa_ocupacao(volume_m3, peso_kg, tipo)
            
            # Score de adequação (0-100)
            # Fatores: viabilidade (50%), margem de segurança (30%), eficiência (20%)
            score = 0
            if ocupacao['viavel']:
                score += 50
                score += min(30, ocupacao['margem_seguranca'] * 0.3)  # Até 30 pontos por margem
                # Eficiência: melhor ocupação = melhor score (até 20 pontos)
                if ocupacao['taxa_ocupacao_principal'] > 70:
                    score += 20
                elif ocupacao['taxa_ocupacao_principal'] > 50:
                    score += 10
            
            # Bonus se for a preferência
            if preferencia and tipo.lower() == preferencia.lower():
                score += 10
            
            avaliacoes.append({
                'tipo_veiculo': tipo,
                'score': round(score, 2),
                'ocupacao': ocupacao,
                'parametros': {
                    'eixos': veiculo.eixos,
                    'capacidade_kg': veiculo.capacidade_kg,
                    'capacidade_m3': veiculo.capacidade_m3,
                    'consumo_km_l': veiculo.consumo_km_l
                }
            })
        
        # Ordena por score (maior primeiro)
        avaliacoes.sort(key=lambda x: x['score'], reverse=True)
        
        # Recomendação principal
        recomendacao = avaliacoes[0] if avaliacoes else None
        
        return {
            'volume_m3': round(volume_m3, 2),
            'peso_kg': round(peso_kg, 2),
            'restricoes_acesso': restricoes,
            'recomendacao_principal': recomendacao,
            'avaliacoes': avaliacoes,
            'num_veiculos_avaliados': len(avaliacoes)
        }
    
    def calcular_viagens_necessarias(
        self,
        volume_m3: float,
        peso_kg: float,
        tipo_veiculo: str,
        fator_ocupacao: float = 0.85
    ) -> Dict:
        """
        Calcula quantas viagens são necessárias
        
        Args:
            volume_m3: Volume total da carga
            peso_kg: Peso total da carga
            tipo_veiculo: Tipo de veículo
            fator_ocupacao: Fator de ocupação
        
        Returns:
            Dict com número de viagens necessárias
        """
        veiculo = PARAMETROS_VEICULOS.get(tipo_veiculo.lower(), PARAMETROS_VEICULOS['truck'])
        
        capacidade_volume = veiculo.capacidade_m3 * fator_ocupacao
        capacidade_peso = veiculo.capacidade_kg
        
        # Viagens necessárias por volume
        viagens_volume = int((volume_m3 / capacidade_volume) + 0.99) if capacidade_volume > 0 else 0
        
        # Viagens necessárias por peso
        viagens_peso = int((peso_kg / capacidade_peso) + 0.99) if capacidade_peso > 0 else 0
        
        # O limitante é o maior
        viagens_necessarias = max(viagens_volume, viagens_peso)
        limitante = "volume" if viagens_volume > viagens_peso else "peso"
        
        return {
            'tipo_veiculo': tipo_veiculo,
            'volume_m3': round(volume_m3, 2),
            'peso_kg': round(peso_kg, 2),
            'viagens_por_volume': viagens_volume,
            'viagens_por_peso': viagens_peso,
            'viagens_necessarias': viagens_necessarias,
            'limitante': limitante,
            'volume_por_viagem_m3': round(volume_m3 / viagens_necessarias, 2) if viagens_necessarias > 0 else 0,
            'peso_por_viagem_kg': round(peso_kg / viagens_necessarias, 2) if viagens_necessarias > 0 else 0
        }

