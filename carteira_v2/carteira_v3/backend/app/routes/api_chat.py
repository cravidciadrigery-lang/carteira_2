from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from flask_socketio import emit, join_room
from app import db, socketio
from app.models.mensagem import Mensagem
from app.core.security import sanitize

bp = Blueprint('api_chat', __name__, url_prefix='/api')

@bp.route('/mensagens/<canal>')
@login_required
def get_mensagens(canal):
    if canal not in ['geral', 'alunos', 'professores', 'livre']:
        return jsonify([])
    
    msgs = Mensagem.query.filter_by(canal=canal).order_by(Mensagem.data.asc()).limit(100).all()
    return jsonify([{
        'autor_nome': m.autor_nome,
        'autor_tipo': m.autor_tipo,
        'texto': m.texto,
        'data': m.data.isoformat()
    } for m in msgs])

@socketio.on('connect')
def handle_connect():
    print(f"Cliente conectado: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    print(f"Cliente desconectado: {request.sid}")

@socketio.on('join')
def handle_join(data):
    if not current_user.is_authenticated:
        return
    canal = data.get('canal')
    if canal:
        join_room(canal)

@socketio.on('chat_message')
def handle_chat_message(data):
    if not current_user.is_authenticated:
        return
    
    canal = data.get('canal')
    texto = sanitize(data.get('texto', '').strip())
    
    if not texto or not canal:
        return
    
    msg = Mensagem(
        canal=canal,
        autor_id=current_user.id,
        autor_nome=current_user.nome,
        autor_tipo=current_user.tipo,
        texto=texto
    )
    db.session.add(msg)
    db.session.commit()
    
    emit('nova_mensagem', {
        'canal': canal,
        'autor_nome': current_user.nome,
        'autor_tipo': current_user.tipo,
        'texto': texto,
        'data': msg.data.isoformat()
    }, broadcast=True, room=canal)
