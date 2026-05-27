from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from flask import current_app
from app.models.aluno import Aluno
from app.models.transacao import Transacao
from app.core.helpers import normalizar_numero

bp = Blueprint('api_ia', __name__, url_prefix='/api/ia')

@bp.route('/previsao')
@login_required
def previsao():
    """Endpoint de previsão de gastos"""
    aluno = Aluno.query.get(current_user.aluno_numero)
    if not aluno:
        return jsonify({'error': 'Aluno não encontrado'}), 404
    
    # Buscar histórico de gastos (últimos 7 dias)
    from datetime import datetime, timedelta
    data_limite = datetime.utcnow() - timedelta(days=7)
    transacoes = Transacao.query.filter(
        Transacao.aluno_numero == aluno.numero,
        Transacao.tipo == 'compra',
        Transacao.data >= data_limite
    ).all()
    
    gastos_diarios = [t.valor for t in transacoes]
    
    previsao = current_app.ia_service.prever_gastos(aluno, gastos_diarios)
    return jsonify(previsao)

@bp.route('/recomendacoes')
@login_required
def recomendacoes():
    """Endpoint de recomendações de poupança"""
    aluno = Aluno.query.get(current_user.aluno_numero)
    if not aluno:
        return jsonify({'error': 'Aluno não encontrado'}), 404
    
    # Calcular gastos por categoria
    from sqlalchemy import func
    gastos_categoria = db.session.query(
        Transacao.categoria, 
        func.sum(Transacao.valor).label('total')
    ).filter(
        Transacao.aluno_numero == aluno.numero,
        Transacao.tipo == 'compra'
    ).group_by(Transacao.categoria).all()
    
    gastos_dict = {c[0]: c[1] for c in gastos_categoria if c[0]}
    
    recomendacoes = current_app.ia_service.recomendar_poupanca(aluno, gastos_dict)
    return jsonify(recomendacoes)
