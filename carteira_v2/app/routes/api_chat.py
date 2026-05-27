from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from flask_socketio import emit, join_room
from app import db, socketio
from app.models.mensagem import Mensagem
from app.utils.security import sanitizar_texto

bp = Blueprint('api_chat', __name__, url_prefix='/api')

@bp.route('/mensagens/<canal>')
@login_required
def get_mensagens(canal):
    if canal not in ['geral', 'alunos', 'professores', 'livre']:
        return jsonify([])
    
    if canal == 'alunos' and current_user.tipo != 'aluno' and current_user.tipo != 'admin':
        return jsonify([])
    if canal == 'professores' and current_user.tipo not in ['professor', 'diretor', 'admin']:
        return jsonify([])
    
    msgs = Mensagem.query.filter_by(canal=canal).order_by(Mensagem.data.asc()).limit(100).all()
    return jsonify([{
        'id': m.id,
        'autor_nome': m.autor_nome,
        'autor_tipo': m.autor_tipo,
        'texto': m.texto,
        'data': m.data.isoformat()
    } for m in msgs])

@socketio.on('connect')
def handle_connect():
    print(f"✅ Cliente conectado: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    print(f"❌ Cliente desconectado: {request.sid}")

@socketio.on('join_canal')
def handle_join_canal(data):
    if not current_user.is_authenticated:
        return
    canal = data.get('canal')
    if canal:
        join_room(canal)
        print(f"📢 {current_user.nome} ({current_user.tipo}) entrou no canal: {canal}")

@socketio.on('chat_message')
def handle_chat_message(data):
    if not current_user.is_authenticated:
        emit('erro', {'mensagem': 'Precisas de estar logado'}, to=request.sid)
        return
    
    canal = data.get('canal')
    texto = sanitizar_texto(data.get('texto', '').strip())
    
    if not texto or not canal:
        return
    
    if not pode_enviar_no_canal(current_user, canal):
        emit('erro', {'mensagem': 'Sem permissão para enviar aqui'}, to=request.sid)
        return
    
    nova_msg = Mensagem(
        canal=canal,
        autor_id=current_user.id,
        autor_nome=current_user.nome,
        autor_tipo=current_user.tipo,
        texto=texto
    )
    db.session.add(nova_msg)
    db.session.commit()
    
    emit('nova_mensagem', {
        'id': nova_msg.id,
        'canal': canal,
        'autor_nome': current_user.nome,
        'autor_tipo': current_user.tipo,
        'texto': texto,
        'data': nova_msg.data.isoformat()
    }, broadcast=True, room=canal)

def pode_enviar_no_canal(user, canal):
    if not user.is_authenticated:
        return False
    if user.tipo == 'admin':
        return True
    if canal == 'alunos':
        return user.tipo == 'aluno'
    if canal == 'professores':
        return user.tipo in ['professor', 'diretor', 'admin']
    if canal == 'geral':
        return user.tipo in ['professor', 'diretor', 'admin']
    if canal == 'livre':
        return user.is_authenticated
    return False
