from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models.aluno import Aluno
from app.models.transacao import Transacao
from app.models.user import User
from app.utils.helpers import normalizar_numero
import hashlib

bp = Blueprint('api_admin', __name__, url_prefix='/api')

@bp.route('/todos_alunos')
@login_required
def todos_alunos():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    alunos = Aluno.query.all()
    return jsonify([{
        'numero': a.numero,
        'nome': a.nome,
        'turma': a.turma,
        'saldo': a.saldo
    } for a in alunos])

@bp.route('/comprar', methods=['POST'])
@login_required
def comprar():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Não autorizado'}), 403
    
    dados = request.json
    num_norm = normalizar_numero(dados.get('numero'))
    aluno = Aluno.query.get(num_norm)
    if not aluno:
        return jsonify({'success': False, 'erro': 'Aluno não encontrado'})
    
    valor = float(dados.get('valor', 0))
    if aluno.saldo < valor:
        return jsonify({'success': False, 'erro': 'Saldo insuficiente'})
    
    aluno.saldo -= valor
    transacao = Transacao(
        aluno_numero=aluno.numero, tipo='compra', valor=valor,
        descricao=dados.get('descricao', 'Compra'), categoria=dados.get('categoria', 'Outros')
    )
    db.session.add(transacao)
    db.session.commit()
    
    return jsonify({'success': True, 'novo_saldo': aluno.saldo})

@bp.route('/cadastrar_aluno', methods=['POST'])
@login_required
def cadastrar_aluno():
    if current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    
    try:
        dados = request.json
        numero = dados.get('numero', '').strip().lower()
        nome = dados.get('nome', '').strip()
        turma = dados.get('turma', '').strip()
        curso = dados.get('curso', '').strip()
        
        if not numero or not nome:
            return jsonify({'success': False, 'erro': 'Número e nome obrigatórios'}), 400
        
        if numero.isdigit():
            numero = 'a' + numero
        
        if Aluno.query.get(numero):
            return jsonify({'success': False, 'erro': f'Aluno {numero} já existe'}), 400
        
        novo_aluno = Aluno(
            numero=numero, nome=nome, turma=turma, curso=curso,
            saldo=0, xp=0,
            password_hash=hashlib.sha256(numero.encode()).hexdigest()
        )
        db.session.add(novo_aluno)
        db.session.commit()
        
        email_aluno = f"{numero}@aluno.epc.pt"
        if not User.query.filter_by(email=email_aluno).first():
            novo_user = User(
                email=email_aluno, nome=nome, tipo='aluno',
                turma=turma, aluno_numero=numero,
                password_hash=hashlib.sha256(numero.encode()).hexdigest()
            )
            db.session.add(novo_user)
            db.session.commit()
        
        return jsonify({'success': True, 'mensagem': f'Aluno {nome} cadastrado! Senha: {numero}'})
    except Exception as e:
        return jsonify({'success': False, 'erro': str(e)}), 500
