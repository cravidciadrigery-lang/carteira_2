"""
Sistema de IA - Determinístico e Controlável
"""
from typing import Dict, List, Any
from datetime import datetime, timedelta
from app.core.helpers import formatar_moeda

class IAService:
    """Motor de IA previsível e configurável"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {
            'dias_analise': 7,
            'limite_sumo': 5.0,
            'saldo_alerta': 3.0,
            'meta_poupanca_mensal': 20.0
        }
    
    def prever_gastos(self, aluno, historico: List[float]) -> Dict[str, Any]:
        """Previsão baseada em média móvel"""
        if not historico or len(historico) < 2:
            return {
                'disponivel': False,
                'mensagem': 'Dados insuficientes para previsão'
            }
        
        media_diaria = sum(historico) / len(historico)
        if media_diaria <= 0 or aluno.saldo <= 0:
            return {
                'disponivel': True,
                'media_diaria': 0,
                'dias_restantes': 999,
                'mensagem': 'Sem gastos registados'
            }
        
        dias_restantes = int(aluno.saldo / media_diaria)
        
        return {
            'disponivel': True,
            'media_diaria': round(media_diaria, 2),
            'dias_restantes': dias_restantes,
            'mensagem': f'Com este ritmo, o saldo dura cerca de {dias_restantes} dias',
            'sugestao': self._gerar_sugestao_poupança(media_diaria)
        }
    
    def recomendar_poupanca(self, aluno, gastos_por_categoria: Dict) -> List[Dict]:
        """Recomendações baseadas em regras"""
        recomendacoes = []
        
        # Regra: Gastos excessivos em sumos
        gasto_sumo = gastos_por_categoria.get('Sumo', 0)
        if gasto_sumo > self.config['limite_sumo']:
            economia = round(gasto_sumo * 0.5, 2)
            recomendacoes.append({
                'categoria': 'alimentacao',
                'titulo': '💡 Troque sumo por água',
                'descricao': f'Gastaste {formatar_moeda(gasto_sumo)} em sumos. Trocar por água poupa até {formatar_moeda(economia)}',
                'economia': economia,
                'prioridade': 'alta'
            })
        
        # Regra: Saldo baixo
        if aluno.saldo < self.config['saldo_alerta']:
            recomendacoes.append({
                'categoria': 'alerta',
                'titulo': '⚠️ Saldo baixo',
                'descricao': f'Teu saldo é {formatar_moeda(aluno.saldo)}. Recomenda-se carregar em breve.',
                'prioridade': 'alta'
            })
        
        # Regra: Meta de poupança
        if aluno.xp < self.config['meta_poupanca_mensal'] * 5:
            restante = self.config['meta_poupanca_mensal'] - (aluno.xp / 5)
            recomendacoes.append({
                'categoria': 'gamificacao',
                'titulo': '🎯 Meta de poupança',
                'descricao': f'Faltam {formatar_moeda(restante)} para atingir a meta mensal de {formatar_moeda(self.config["meta_poupanca_mensal"])}',
                'prioridade': 'media'
            })
        
        return recomendacoes
    
    def _gerar_sugestao_poupança(self, media_diaria: float) -> str:
        """Gera sugestão personalizada"""
        if media_diaria > 3:
            return "💡 Dica: Reduzir pequenos gastos diários pode prolongar o saldo"
        elif media_diaria > 5:
            return "💡 Dica: Levar lanche de casa em vez de comprar na cantina"
        return "💡 Dica: Continue assim! Estás a gerir bem o teu saldo"
    
    def atualizar_config(self, novas_configs: Dict):
        """Atualiza configurações da IA (apenas admin)"""
        self.config.update(novas_configs)
        return {'success': True, 'config': self.config}
