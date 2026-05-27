"""
Application Factory - Coração da aplicação
"""
from flask import Flask, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_socketio import SocketIO
from datetime import datetime

from app.config import Config
from app.core.security import init_limiter, generate_csrf_token
from app.core.logger import setup_logger
from app.services.ia_service import IAService

# Extensões globais
db = SQLAlchemy()
login_manager = LoginManager()
socketio = SocketIO()
logger = setup_logger()

def create_app(config_class=Config):
    """Factory pattern para criação da aplicação"""
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='../static',
                static_url_path='/static')
    
    app.config.from_object(config_class)
    
    # Inicializar extensões
    db.init_app(app)
    login_manager.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    init_limiter(app)
    
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Faça login para continuar'
    
    # Serviços globais
    app.ia_service = IAService()
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))
    
    # Health check
    @app.route('/health')
    def health_check():
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'version': '3.0.0',
            'ia_enabled': app.ia_service is not None
        })
    
    # Context processor para CSRF
    @app.context_processor
    def inject_csrf():
        return {'csrf_token': generate_csrf_token()}
    
    # Importar e registar blueprints
    from app.routes import auth, pages, api_aluno, api_admin, api_chat, api_ia
    
    app.register_blueprint(auth.bp)
    app.register_blueprint(pages.bp)
    app.register_blueprint(api_aluno.bp)
    app.register_blueprint(api_admin.bp)
    app.register_blueprint(api_chat.bp)
    app.register_blueprint(api_ia.bp)
    
    logger.info(f"Aplicação inicializada em {'DEBUG' if app.debug else 'PRODUCTION'} modo")
    
    return app
