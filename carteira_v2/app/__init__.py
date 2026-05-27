"""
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
