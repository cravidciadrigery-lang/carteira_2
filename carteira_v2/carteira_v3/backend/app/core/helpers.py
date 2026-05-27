"""
Funções auxiliares
"""
import re
from typing import Optional, Tuple

_NIVEL_CACHE = {}

def normalizar_numero(numero: Optional[str]) -> Optional[str]:
    """Normaliza número de aluno para formato 'aXXXX'"""
    if not numero:
        return None
    numero = str(numero).strip().lower()
    if numero.isdigit():
        return f'a{numero}'
    if numero.startswith('a') and numero[1:].isdigit():
        return numero
    match = re.search(r'(\d+)$', numero)
    return f'a{match.group(1)}' if match else None

def calcular_nivel(xp: int) -> Tuple[int, str]:
    """Calcula nível baseado em XP (com cache)"""
    cache_key = xp // 10
    if cache_key in _NIVEL_CACHE:
        return _NIVEL_CACHE[cache_key]
    
    if xp < 100:
        nivel = (1, "🥉 Bronze")
    elif xp < 300:
        nivel = (2, "🥈 Prata")
    elif xp < 600:
        nivel = (3, "🥇 Ouro")
    else:
        nivel = (4, "💎 Platina")
    
    _NIVEL_CACHE[cache_key] = nivel
    return nivel

def formatar_moeda(valor: float) -> str:
    """Formata valor em moeda"""
    return f"{valor:.2f} €"

def formatar_data(data) -> str:
    """Formata data para exibição"""
    if not data:
        return ""
    return data.strftime('%d/%m/%Y')
