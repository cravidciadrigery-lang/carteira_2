from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models.turma import Turma
from app.models.curso import Curso

bp = Blueprint('api_turmas', __name__, url_prefix='/api')

@bp.route('/turmas')
@login_required
def get_turmas():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    turmas = Turma.query.all()
    return jsonify([{'codigo': t.codigo, 'descricao': t.descricao} for t in turmas])

@bp.route('/cursos')
@login_required
def get_cursos():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    cursos = Curso.query.all()
    return jsonify([{'codigo': c.codigo, 'nome': c.nome} for c in cursos])

@bp.route('/adicionar_turma', methods=['POST'])
@login_required
def adicionar_turma():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    
    dados = request.json
    codigo = dados.get('codigo')
    descricao = dados.get('descricao')
    
    if not codigo:
        return jsonify({'success': False, 'erro': 'Código obrigatório'})
    
    if Turma.query.filter_by(codigo=codigo).first():
        return jsonify({'success': False, 'erro': 'Turma já existe'})
    
    db.session.add(Turma(codigo=codigo, descricao=descricao or codigo))
    db.session.commit()
    return jsonify({'success': True, 'mensagem': 'Turma adicionada'})

@bp.route('/adicionar_curso', methods=['POST'])
@login_required
def adicionar_curso():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    
    dados = request.json
    codigo = dados.get('codigo')
    nome = dados.get('nome')
    
    if not codigo or not nome:
        return jsonify({'success': False, 'erro': 'Código e nome obrigatórios'})
    
    if Curso.query.filter_by(codigo=codigo).first():
        return jsonify({'success': False, 'erro': 'Curso já existe'})
    
    db.session.add(Curso(codigo=codigo, nome=nome))
    db.session.commit()
    return jsonify({'success': True, 'mensagem': 'Curso adicionado'})
