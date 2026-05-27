from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models.aluno import Aluno
from app.models.transacao import Transacao
from app.utils.helpers import normalizar_numero, calcular_nivel

bp = Blueprint('api_aluno', __name__, url_prefix='/api')

@bp.route('/current_user')
@login_required
def current_user_info():
    return jsonify({
        'success': True,
        'nome': current_user.nome,
        'tipo': current_user.tipo,
        'aluno_numero': current_user.aluno_numero
    })

@bp.route('/aluno/<numero>')
@login_required
def get_aluno(numero):
    num_norm = normalizar_numero(numero)
    
    if current_user.tipo == 'aluno':
        if not current_user.aluno_numero or num_norm != current_user.aluno_numero:
            return jsonify({'success': False, 'erro': 'Sem permissão'}), 403
    
    aluno = Aluno.query.get(num_norm)
    if not aluno:
        return jsonify({'success': False, 'erro': 'Aluno não encontrado'})
    
    nivel_num, nivel_nome = calcular_nivel(aluno.xp)
    return jsonify({
        'success': True,
        'nome': aluno.nome,
        'numero': aluno.numero,
        'turma': aluno.turma,
        'saldo': aluno.saldo,
        'nivel_nome': nivel_nome,
        'xp': aluno.xp,
        'streak': aluno.streak
    })

@bp.route('/historico/<numero>')
@login_required
def get_historico(numero):
    num_norm = normalizar_numero(numero)
    
    if current_user.tipo == 'aluno':
        if not current_user.aluno_numero or num_norm != current_user.aluno_numero:
            return jsonify({'success': False, 'erro': 'Sem permissão'}), 403
    
    transacoes = Transacao.query.filter_by(aluno_numero=num_norm).order_by(Transacao.data.desc()).limit(20).all()
    return jsonify([{
        'descricao': t.descricao,
        'valor': t.valor,
        'data': t.data.isoformat()
    } for t in transacoes])

@bp.route('/ranking')
@login_required
def get_ranking():
    alunos = Aluno.query.order_by(Aluno.xp.desc()).limit(10).all()
    return jsonify([{'nome': a.nome, 'xp': a.xp} for a in alunos])

@bp.route('/transferir', methods=['POST'])
@login_required
def transferir():
    try:
        dados = request.json
        origem = normalizar_numero(dados.get('origem'))
        destino = normalizar_numero(dados.get('destino'))
        valor = float(dados.get('valor', 0))
        
        if origem == destino:
            return jsonify({'success': False, 'erro': 'Não podes transferir para ti mesmo'})
        if valor <= 0:
            return jsonify({'success': False, 'erro': 'Valor inválido'})
        
        if current_user.tipo != 'admin':
            if not current_user.aluno_numero or current_user.aluno_numero != origem:
                return jsonify({'success': False, 'erro': 'Não podes transferir dinheiro de outra conta'}), 403
        
        aluno_origem = Aluno.query.get(origem)
        aluno_destino = Aluno.query.get(destino)
        
        if not aluno_origem or not aluno_destino:
            return jsonify({'success': False, 'erro': 'Aluno não encontrado'})
        if aluno_origem.saldo < valor:
            return jsonify({'success': False, 'erro': f'Saldo insuficiente (Saldo: {aluno_origem.saldo}€)'})
        
        aluno_origem.saldo -= valor
        aluno_destino.saldo += valor
        
        t1 = Transacao(aluno_numero=origem, tipo='transferencia', valor=valor,
                       descricao=f'Transferência enviada para {destino}', categoria='Transferência')
        t2 = Transacao(aluno_numero=destino, tipo='transferencia', valor=valor,
                       descricao=f'Transferência recebida de {origem}', categoria='Transferência')
        db.session.add(t1)
        db.session.add(t2)
        db.session.commit()
        
        return jsonify({'success': True, 'mensagem': f'{valor}€ transferido para {destino}', 'novo_saldo': aluno_origem.saldo})
    except Exception as e:
        return jsonify({'success': False, 'erro': str(e)}), 500

@bp.route('/carregar', methods=['POST'])
@login_required
def carregar():
    dados = request.json
    num_norm = normalizar_numero(dados.get('numero'))
    
    if current_user.tipo != 'admin':
        if not current_user.aluno_numero or num_norm != current_user.aluno_numero:
            return jsonify({'success': False, 'erro': 'Não podes carregar saldo de outra conta'}), 403
    
    aluno = Aluno.query.get(num_norm)
    if not aluno:
        return jsonify({'success': False, 'erro': 'Aluno não encontrado'})
    
    valor = float(dados.get('valor', 0))
    if valor <= 0:
        return jsonify({'success': False, 'erro': 'Valor inválido'})
    
    aluno.saldo += valor
    aluno.xp += int(valor * 2)
    
    transacao = Transacao(
        aluno_numero=aluno.numero, tipo='carregamento', valor=valor,
        descricao=f'Carregamento de {valor}€', categoria='Carregamento'
    )
    db.session.add(transacao)
    db.session.commit()
    
    novo_nivel, _ = calcular_nivel(aluno.xp)
    subiu = novo_nivel > aluno.nivel
    if subiu:
        aluno.nivel = novo_nivel
        db.session.commit()
    
    return jsonify({'success': True, 'novo_saldo': aluno.saldo, 'subiu_nivel': subiu, 'novo_nivel': novo_nivel})
