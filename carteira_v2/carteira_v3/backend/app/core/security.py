"""
Módulo de segurança: CSRF, sanitização, rate limiting
"""
import secrets
import html
from functools import wraps
from flask import session, request, jsonify, current_app
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, default_limits=["100 per minute"])

def init_limiter(app):
    """Inicializa o rate limiter"""
    limiter.init_app(app)
    return limiter

def generate_csrf_token():
    """Gera token CSRF"""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

def validate_csrf():
    """Valida token CSRF"""
    token = request.headers.get('X-CSRF-Token')
    if not token:
        return False
    return secrets.compare_digest(token, session.get('_csrf_token', ''))

def sanitize(text, max_length=5000):
    """Sanitiza input do utilizador"""
    if not text or not isinstance(text, str):
        return ""
    if len(text) > max_length:
        text = text[:max_length] + "..."
    return html.escape(text)

def csrf_protect(f):
    """Decorator para proteção CSRF"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.method in ['POST', 'PUT', 'DELETE']:
            if not validate_csrf():
                return jsonify({'error': 'CSRF token inválido'}), 403
        return f(*args, **kwargs)
    return decorated
