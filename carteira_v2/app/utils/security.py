"""
Segurança: CSRF, sanitização.
"""

import secrets
from functools import wraps
from flask import session, request, jsonify

def generate_csrf_token():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

def validate_csrf_token(token=None):
    if not token:
        token = request.headers.get('X-CSRF-Token')
    if not token:
        return False
    return secrets.compare_digest(token, session.get('_csrf_token', ''))

def sanitizar_texto(texto):
    if not texto or not isinstance(texto, str):
        return ""
    if len(texto) > 5000:
        texto = texto[:5000] + "..."
    import html
    return html.escape(texto)
