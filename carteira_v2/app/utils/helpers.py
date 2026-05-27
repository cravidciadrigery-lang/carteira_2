"""
Funções auxiliares.
"""

import re

def normalizar_numero(numero):
    if not numero:
        return None
    numero = str(numero).strip().lower()
    if numero.isdigit():
        return f'a{numero}'
    if numero.startswith('a') and numero[1:].isdigit():
        return numero
    match = re.search(r'(\d+)$', numero)
    if match:
        return f'a{match.group(1)}'
    return None

def calcular_nivel(xp):
    if xp < 100:
        return 1, "🥉 Bronze"
    elif xp < 300:
        return 2, "🥈 Prata"
    elif xp < 600:
        return 3, "🥇 Ouro"
    else:
        return 4, "💎 Platina"
