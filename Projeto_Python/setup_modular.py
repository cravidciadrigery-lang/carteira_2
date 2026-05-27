#!/usr/bin/env python
"""
Script automático para criar a estrutura modular do projeto.
Corre este script e ele cria todas as pastas e ficheiros necessários.
"""

import os
import shutil

# ==========================================
# CONFIGURAÇÃO
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
V2_DIR = os.path.join(BASE_DIR, 'carteira_v2')

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================

def criar_pasta(caminho):
    """Cria uma pasta se não existir."""
    if not os.path.exists(caminho):
        os.makedirs(caminho)
        print(f"📁 Criada: {caminho}")

def criar_ficheiro(caminho, conteudo):
    """Cria um ficheiro com o conteúdo especificado."""
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(conteudo)
    print(f"📄 Criado: {caminho}")

# ==========================================
# ESTRUTURA DE PASTAS
# ==========================================

print("🚀 A criar estrutura modular...")
print("=" * 50)

# Pastas principais
pastas = [
    V2_DIR,
    os.path.join(V2_DIR, 'app'),
    os.path.join(V2_DIR, 'app', 'models'),
    os.path.join(V2_DIR, 'app', 'routes'),
    os.path.join(V2_DIR, 'app', 'services'),
    os.path.join(V2_DIR, 'app', 'utils'),
    os.path.join(V2_DIR, 'templates'),
    os.path.join(V2_DIR, 'static'),
    os.path.join(V2_DIR, 'logs'),
]

for pasta in pastas:
    criar_pasta(pasta)

# ==========================================
# FICHEIROS DE CONFIGURAÇÃO
# ==========================================

# requirements.txt
requirements = """Flask==3.0.3
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.3
Flask-SocketIO==5.3.6
eventlet==0.35.2
python-dotenv==1.0.1
Flask-Migrate==4.0.7
"""
criar_ficheiro(os.path.join(V2_DIR, 'requirements.txt'), requirements)

# .env
env_file = """SECRET_KEY=epc-chaves-2026-ciadrigery-seguro
DATABASE_URL=sqlite:///escola_epc.db
FLASK_ENV=development
LOG_LEVEL=INFO
CORS_ALLOWED_ORIGINS=http://localhost:5000,http://127.0.0.1:5000
"""
criar_ficheiro(os.path.join(V2_DIR, '.env'), env_file)

# ==========================================
# app/config.py
# ==========================================
config_py = '''"""
Configuração centralizada.
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key')
    DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///escola_epc.db')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_SECURE = not DEBUG
    SESSION_COOKIE_HTTPONLY = True
    CORS_ALLOWED_ORIGINS = os.environ.get('CORS_ALLOWED_ORIGINS', 'http://localhost:5000').split(',')

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

def get_config():
    env = os.environ.get('FLASK_ENV', 'development')
    return DevelopmentConfig() if env == 'development' else ProductionConfig()
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'config.py'), config_py)

# ==========================================
# app/utils/helpers.py
# ==========================================
helpers_py = '''"""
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
    match = re.search(r'(\\d+)$', numero)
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
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'utils', 'helpers.py'), helpers_py)

# ==========================================
# app/utils/security.py
# ==========================================
security_py = '''"""
Segurança: CSRF, rate limiting, sanitização.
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

def csrf_protect(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.method in ['POST', 'PUT', 'DELETE']:
            if not validate_csrf_token():
                return jsonify({'error': 'CSRF token inválido'}), 403
        return f(*args, **kwargs)
    return decorated

def sanitizar_texto(texto):
    if not texto or not isinstance(texto, str):
        return ""
    if len(texto) > 5000:
        texto = texto[:5000] + "..."
    import html
    return html.escape(texto)
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'utils', 'security.py'), security_py)

# ==========================================
# app/__init__.py
# ==========================================
init_py = '''"""
Application Factory.
"""

from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_socketio import SocketIO
from datetime import datetime

db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO()

def create_app():
    from app.config import get_config
    
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(get_config())
    
    db.init_app(app)
    login_manager.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    
    login_manager.login_view = 'auth.login'
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))
    
    @app.route('/health')
    def health():
        return jsonify({'status': 'ok', 'timestamp': datetime.utcnow().isoformat()})
    
    from app.routes import auth, pages, api_aluno, api_admin, api_chat, api_turmas
    
    app.register_blueprint(auth.bp)
    app.register_blueprint(pages.bp)
    app.register_blueprint(api_aluno.bp)
    app.register_blueprint(api_admin.bp)
    app.register_blueprint(api_chat.bp)
    app.register_blueprint(api_turmas.bp)
    
    return app
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', '__init__.py'), init_py)

# ==========================================
# app/models/__init__.py
# ==========================================
models_init = '''from app.models.user import User
from app.models.aluno import Aluno
from app.models.transacao import Transacao
from app.models.mensagem import Mensagem
from app.models.turma import Turma
from app.models.curso import Curso
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', '__init__.py'), models_init)

# ==========================================
# app/models/user.py
# ==========================================
user_py = '''from app import db
from flask_login import UserMixin
import hashlib
from datetime import datetime

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(20), default='aluno')
    turma = db.Column(db.String(10), nullable=True)
    aluno_numero = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def check_password(self, password):
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', 'user.py'), user_py)

# ==========================================
# app/models/aluno.py
# ==========================================
aluno_py = '''from app import db
import hashlib
from datetime import datetime

class Aluno(db.Model):
    __tablename__ = 'alunos'
    numero = db.Column(db.String(20), primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    turma = db.Column(db.String(10))
    curso = db.Column(db.String(100))
    saldo = db.Column(db.Float, default=0)
    nivel = db.Column(db.Integer, default=1)
    xp = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=0)
    password_hash = db.Column(db.String(200))
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', 'aluno.py'), aluno_py)

# ==========================================
# app/models/transacao.py
# ==========================================
transacao_py = '''from app import db
from datetime import datetime

class Transacao(db.Model):
    __tablename__ = 'transacoes'
    id = db.Column(db.Integer, primary_key=True)
    aluno_numero = db.Column(db.String(20), db.ForeignKey('alunos.numero'))
    tipo = db.Column(db.String(20))
    valor = db.Column(db.Float)
    descricao = db.Column(db.String(200))
    categoria = db.Column(db.String(50))
    data = db.Column(db.DateTime, default=datetime.utcnow)
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', 'transacao.py'), transacao_py)

# ==========================================
# app/models/mensagem.py
# ==========================================
mensagem_py = '''from app import db
from datetime import datetime

class Mensagem(db.Model):
    __tablename__ = 'mensagens'
    id = db.Column(db.Integer, primary_key=True)
    canal = db.Column(db.String(50))
    autor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    autor_nome = db.Column(db.String(100))
    autor_tipo = db.Column(db.String(20))
    texto = db.Column(db.String(500))
    data = db.Column(db.DateTime, default=datetime.utcnow)
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', 'mensagem.py'), mensagem_py)

# ==========================================
# app/models/turma.py
# ==========================================
turma_py = '''from app import db

class Turma(db.Model):
    __tablename__ = 'turmas'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(10), unique=True)
    descricao = db.Column(db.String(100))
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', 'turma.py'), turma_py)

# ==========================================
# app/models/curso.py
# ==========================================
curso_py = '''from app import db

class Curso(db.Model):
    __tablename__ = 'cursos'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True)
    nome = db.Column(db.String(100))
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'models', 'curso.py'), curso_py)

# ==========================================
# app/routes/__init__.py
# ==========================================
routes_init = '''from app.routes import auth, pages, api_aluno, api_admin, api_chat, api_turmas
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'routes', '__init__.py'), routes_init)

# ==========================================
# app/routes/auth.py
# ==========================================
auth_py = '''from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, current_user
from app import db
from app.models.user import User
from app.models.aluno import Aluno
from app.utils.helpers import normalizar_numero
import hashlib

bp = Blueprint('auth', __name__, url_prefix='/')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('pages.aluno_dashboard'))
    
    if request.method == 'POST':
        identificador = request.form.get('email')
        senha = request.form.get('senha')
        
        user = User.query.filter_by(email=identificador).first()
        
        if not user:
            num_norm = normalizar_numero(identificador)
            if num_norm:
                user = User.query.filter_by(aluno_numero=num_norm).first()
        
        if user and user.check_password(senha):
            login_user(user)
            flash(f'Bem-vindo, {user.nome}!', 'success')
            if user.tipo == 'admin':
                return redirect(url_for('pages.admin_dashboard'))
            return redirect(url_for('pages.aluno_dashboard'))
        else:
            flash('Credenciais inválidas.', 'danger')
    
    return render_template('login.html')

@bp.route('/recuperar_senha', methods=['GET', 'POST'])
def recuperar_senha():
    if request.method == 'POST':
        identificador = request.form.get('identificador')
        user = User.query.filter_by(email=identificador).first()
        if not user:
            num_norm = normalizar_numero(identificador)
            if num_norm:
                user = User.query.filter_by(aluno_numero=num_norm).first()
        if user:
            nova_senha = user.aluno_numero if user.aluno_numero else user.email.split('@')[0]
            user.set_password(nova_senha)
            db.session.commit()
            flash(f'Nova senha: {nova_senha}')
        else:
            flash('Utilizador não encontrado')
        return redirect(url_for('auth.login'))
    return render_template('recuperar_senha.html')

@bp.route('/logout')
def logout():
    logout_user()
    flash('Sessão terminada.')
    return redirect(url_for('auth.login'))
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'routes', 'auth.py'), auth_py)

# ==========================================
# app/routes/pages.py
# ==========================================
pages_py = '''from flask import Blueprint, render_template
from flask_login import login_required, current_user

bp = Blueprint('pages', __name__, url_prefix='/')

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/aluno')
@login_required
def aluno_dashboard():
    return render_template('aluno_dashboard.html')

@bp.route('/admin')
@login_required
def admin_dashboard():
    if current_user.tipo != 'admin':
        return redirect(url_for('pages.aluno_dashboard'))
    return render_template('admin_dashboard.html')

@bp.route('/definicoes')
@login_required
def definicoes():
    return render_template('definicoes.html')
'''
criar_ficheiro(os.path.join(V2_DIR, 'app', 'routes', 'pages.py'), pages_py)

# ==========================================
# run.py
# ==========================================
run_py = '''from app import create_app, socketio

app = create_app()

if __name__ == '__main__':
    print("=" * 50)
    print("🚀 CARTEIRA ESCOLAR EPC - VERSÃO MODULAR")
    print("=" * 50)
    print("🔐 Admin: admin@epc.pt / admin123")
    print("🔐 Aluno: a4733 / a4733")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
'''
criar_ficheiro(os.path.join(V2_DIR, 'run.py'), run_py)

print("=" * 50)
print("✅ ESTRUTURA MODULAR CRIADA COM SUCESSO!")
print("📁 Pasta criada: carteira_v2/")
print("")
print("🚀 PARA TESTAR:")
print("   cd carteira_v2")
print("   pip install -r requirements.txt")
print("   python run.py")
print("=" * 50)