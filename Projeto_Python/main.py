import os
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_socketio import SocketIO, emit, join_room
from functools import wraps
from datetime import datetime
import hashlib

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'epc-chaves-2026-ciadrigery')

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///escola_epc.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

socketio = SocketIO(app, cors_allowed_origins="*")

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ==========================================
# MODELOS
# ==========================================

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(200))
    tipo = db.Column(db.String(20), default='aluno')
    turma = db.Column(db.String(10), nullable=True)
    aluno_numero = db.Column(db.String(20), nullable=True)

class Aluno(db.Model):
    numero = db.Column(db.String(20), primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    turma = db.Column(db.String(10))
    curso = db.Column(db.String(100))
    saldo = db.Column(db.Float, default=0)
    nivel = db.Column(db.Integer, default=1)
    xp = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=0)
    password_hash = db.Column(db.String(200))

class Transacao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    aluno_numero = db.Column(db.String(20), db.ForeignKey('aluno.numero'))
    tipo = db.Column(db.String(20))
    valor = db.Column(db.Float)
    descricao = db.Column(db.String(200))
    categoria = db.Column(db.String(50))
    data = db.Column(db.DateTime, default=datetime.utcnow)

class Conquista(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    aluno_numero = db.Column(db.String(20), db.ForeignKey('aluno.numero'))
    nome = db.Column(db.String(100))
    descricao = db.Column(db.String(200))
    data = db.Column(db.DateTime, default=datetime.utcnow)

class Mensagem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    canal = db.Column(db.String(50))
    autor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    autor_nome = db.Column(db.String(100))
    autor_tipo = db.Column(db.String(20))
    autor_turma = db.Column(db.String(10), nullable=True)
    texto = db.Column(db.String(500))
    data = db.Column(db.DateTime, default=datetime.utcnow)

class ResponsavelTurma(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    turma = db.Column(db.String(10))

class Turma(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(10), unique=True)
    descricao = db.Column(db.String(100))

class Curso(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True)
    nome = db.Column(db.String(100))

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================

def normalizar_numero(numero):
    if not numero:
        return numero
    numero = str(numero).strip().lower()
    if numero.isdigit():
        numero = 'a' + numero
    return numero

def calcular_nivel(xp):
    if xp < 100:
        return 1, "🥉 Bronze"
    elif xp < 300:
        return 2, "🥈 Prata"
    elif xp < 600:
        return 3, "🥇 Ouro"
    else:
        return 4, "💎 Platina"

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
        if user.tipo in ['professor', 'diretor', 'admin']:
            return True
        responsavel = ResponsavelTurma.query.filter_by(user_id=user.id).first()
        return responsavel is not None
    if canal == 'livre':
        return user.is_authenticated
    return False

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    db.create_all()
    
    # ==========================================
    # ALUNOS DA EPC
    # ==========================================
    alunos_epc = [
        ('a4733', 'Ciadrigery Cravid', '12', 'IG025 - Informática de Gestão', 15.50),
        ('a4755', 'Renato Gonçalves', '12', 'IG025 - Informática de Gestão', 12.00),
        ('a4802', 'Norberto Cardoso', '12', 'GPSI023 - Gestão e Programação', 20.00),
        ('a4806', 'Áurea Melo', '9', 'CP022 - Cozinha', 18.00),
        ('a4807', 'Nelson Alves', '12', 'IG025 - Informática de Gestão', 14.00),
    ]
    
    for num, nome, turma, curso, saldo in alunos_epc:
        if not Aluno.query.get(num):
            aluno = Aluno(
                numero=num, nome=nome, turma=turma, curso=curso,
                saldo=saldo, xp=int(saldo*5),
                password_hash=hashlib.sha256(num.encode()).hexdigest()
            )
            db.session.add(aluno)
            
            email_aluno = f"{num}@aluno.epc.pt"
            if not User.query.filter_by(email=email_aluno).first():
                user = User(
                    email=email_aluno, nome=nome, tipo='aluno',
                    turma=turma, aluno_numero=num,
                    password_hash=hashlib.sha256(num.encode()).hexdigest()
                )
                db.session.add(user)
    
    # ==========================================
    # PROFESSORES E DIRETOR
    # ==========================================
    funcionarios = [
        ('d1001', 'Elcemir Paço Cunha', 'diretor', None),
        ('p1002', 'Priscila de Faria Pinto', 'professor', '12'),
        ('p1003', 'Flávia de Souza Bastos', 'professor', '12'),
        ('p1004', 'Luciana Moreira Chedier', 'professor', '12'),
        ('p1005', 'Darlan de Oliveira Lula', 'professor', '12'),
        ('p1006', 'Bruno Defilippo Horta', 'professor', '12'),
        ('p1007', 'Márcio de Oliveira Resende Souza', 'professor', '12'),
    ]
    
    for num, nome, tipo, turma in funcionarios:
        email = f"{num}@epc.pt"
        if not User.query.filter_by(email=email).first():
            user = User(
                email=email,
                nome=nome,
                tipo=tipo,
                turma=turma,
                aluno_numero=num,
                password_hash=hashlib.sha256(num.encode()).hexdigest()
            )
            db.session.add(user)
    
    # ==========================================
    # TURMAS DISPONÍVEIS
    # ==========================================
    turmas_default = [
        ('12', '12 - Informática de Gestão'),
        ('13', '13 - Informática de Gestão'),
        ('14', '14 - Informática de Gestão'),
        ('9', '9 - Cozinha'),
        ('10', '10 - Eletrotecnia'),
    ]
    for cod, desc in turmas_default:
        if not Turma.query.filter_by(codigo=cod).first():
            db.session.add(Turma(codigo=cod, descricao=desc))
    
    # ==========================================
    # CURSOS DISPONÍVEIS
    # ==========================================
    cursos_default = [
        ('IG025', 'IG025 - Informática de Gestão'),
        ('GPSI023', 'GPSI023 - Gestão e Programação'),
        ('CP022', 'CP022 - Cozinha'),
        ('MEC021', 'MEC021 - Mecatrónica'),
        ('TUR021', 'TUR021 - Turismo'),
        ('CMRPP023', 'CMRPP023 - Comunicação e Marketing'),
    ]
    for cod, nome in cursos_default:
        if not Curso.query.filter_by(codigo=cod).first():
            db.session.add(Curso(codigo=cod, nome=nome))
    
    # ==========================================
    # ADMIN DA CANTINA
    # ==========================================
    if not User.query.filter_by(email='admin@epc.pt').first():
        admin = User(
            email='admin@epc.pt', 
            nome='Administrador Cantina', 
            tipo='admin',
            password_hash=hashlib.sha256('admin123'.encode()).hexdigest()
        )
        db.session.add(admin)
    
    db.session.commit()
    print("✅ Base de dados criada/verificada com sucesso!")

# ==========================================
# ROTAS (COM VERIFICAÇÃO MANUAL DE SEGURANÇA)
# ==========================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identificador = request.form.get('email')
        senha = request.form.get('senha')
        
        user = User.query.filter_by(email=identificador).first()
        
        if not user:
            num_norm = normalizar_numero(identificador)
            aluno = Aluno.query.get(num_norm)
            if aluno:
                user = User.query.filter_by(email=f"{aluno.numero}@aluno.epc.pt").first()
                if not user:
                    user = User(
                        email=f"{aluno.numero}@aluno.epc.pt",
                        nome=aluno.nome, tipo='aluno', turma=aluno.turma,
                        aluno_numero=aluno.numero,
                        password_hash=aluno.password_hash
                    )
                    db.session.add(user)
                    db.session.commit()
        
        if user and user.password_hash == hashlib.sha256(senha.encode()).hexdigest():
            login_user(user)
            flash(f'Bem-vindo, {user.nome}!')
            if user.tipo == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('aluno_dashboard'))
        else:
            flash('Credenciais inválidas.')
    
    return render_template('login.html')

@app.route('/recuperar_senha', methods=['GET', 'POST'])
def recuperar_senha():
    if request.method == 'POST':
        identificador = request.form.get('identificador')
        user = User.query.filter_by(email=identificador).first()
        if not user:
            num_norm = normalizar_numero(identificador)
            user = User.query.filter_by(aluno_numero=num_norm).first()
        if user:
            nova_senha = user.aluno_numero if user.aluno_numero else user.email.split('@')[0]
            user.password_hash = hashlib.sha256(nova_senha.encode()).hexdigest()
            if user.aluno_numero:
                aluno = Aluno.query.get(user.aluno_numero)
                if aluno:
                    aluno.password_hash = hashlib.sha256(nova_senha.encode()).hexdigest()
            db.session.commit()
            flash(f'Nova senha: {nova_senha}')
        else:
            flash('Utilizador não encontrado')
        return redirect(url_for('login'))
    return render_template('recuperar_senha.html')

@app.route('/logout')
def logout():
    logout_user()
    flash('Sessão terminada.')
    return redirect(url_for('login'))

# ==========================================
# ROTAS PROTEGIDAS (COM VERIFICAÇÃO MANUAL)
# ==========================================

@app.route('/aluno')
def aluno_dashboard():
    if not current_user.is_authenticated:
        flash('Precisas de fazer login primeiro.')
        return redirect(url_for('login'))
    return render_template('aluno_dashboard.html')

@app.route('/admin')
def admin_dashboard():
    if not current_user.is_authenticated:
        flash('Precisas de fazer login primeiro.')
        return redirect(url_for('login'))
    if current_user.tipo != 'admin':
        flash('Acesso negado. Apenas administradores.')
        return redirect(url_for('aluno_dashboard'))
    return render_template('admin_dashboard.html')

@app.route('/definicoes')
def definicoes():
    if not current_user.is_authenticated:
        flash('Precisas de fazer login primeiro.')
        return redirect(url_for('login'))
    return render_template('definicoes.html')

# ==========================================
# API - ALTERAR SENHA
# ==========================================

@app.route('/api/alterar_senha', methods=['POST'])
def alterar_senha():
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autorizado'}), 401
    
    dados = request.json
    senha_atual = dados.get('senha_atual')
    nova_senha = dados.get('nova_senha')
    
    if not senha_atual or not nova_senha:
        return jsonify({'success': False, 'erro': 'Preenche todos os campos'})
    
    if len(nova_senha) < 4:
        return jsonify({'success': False, 'erro': 'A nova senha deve ter pelo menos 4 caracteres'})
    
    senha_hash = hashlib.sha256(senha_atual.encode()).hexdigest()
    if current_user.password_hash != senha_hash:
        return jsonify({'success': False, 'erro': 'Senha atual incorreta'})
    
    current_user.password_hash = hashlib.sha256(nova_senha.encode()).hexdigest()
    
    if current_user.aluno_numero:
        aluno = Aluno.query.get(current_user.aluno_numero)
        if aluno:
            aluno.password_hash = hashlib.sha256(nova_senha.encode()).hexdigest()
    
    db.session.commit()
    return jsonify({'success': True, 'mensagem': 'Senha alterada com sucesso!'})

# ==========================================
# API - TURMAS E CURSOS
# ==========================================

@app.route('/api/turmas')
def get_turmas():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    turmas = Turma.query.all()
    return jsonify([{'codigo': t.codigo, 'descricao': t.descricao} for t in turmas])

@app.route('/api/cursos')
def get_cursos():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    cursos = Curso.query.all()
    return jsonify([{'codigo': c.codigo, 'nome': c.nome} for c in cursos])

@app.route('/api/adicionar_turma', methods=['POST'])
def adicionar_turma():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    dados = request.json
    codigo = dados.get('codigo')
    descricao = dados.get('descricao')
    
    if not codigo or not descricao:
        return jsonify({'success': False, 'erro': 'Código e descrição são obrigatórios'})
    
    if Turma.query.filter_by(codigo=codigo).first():
        return jsonify({'success': False, 'erro': 'Turma já existe!'})
    
    db.session.add(Turma(codigo=codigo, descricao=descricao))
    db.session.commit()
    return jsonify({'success': True, 'mensagem': 'Turma adicionada!'})

@app.route('/api/adicionar_curso', methods=['POST'])
def adicionar_curso():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    dados = request.json
    codigo = dados.get('codigo')
    nome = dados.get('nome')
    
    if not codigo or not nome:
        return jsonify({'success': False, 'erro': 'Código e nome são obrigatórios'})
    
    if Curso.query.filter_by(codigo=codigo).first():
        return jsonify({'success': False, 'erro': 'Curso já existe!'})
    
    db.session.add(Curso(codigo=codigo, nome=nome))
    db.session.commit()
    return jsonify({'success': True, 'mensagem': 'Curso adicionado!'})

# ==========================================
# API - UTILIZADOR ATUAL
# ==========================================

@app.route('/api/current_user')
def current_user_info():
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autenticado'}), 401
    return jsonify({
        'success': True,
        'nome': current_user.nome,
        'tipo': current_user.tipo,
        'aluno_numero': current_user.aluno_numero
    })

@app.route('/api/todos_alunos')
def todos_alunos():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    alunos = Aluno.query.all()
    return jsonify([{
        'numero': a.numero,
        'nome': a.nome,
        'turma': a.turma,
        'saldo': a.saldo
    } for a in alunos])

@app.route('/api/aluno/<numero>')
def get_aluno(numero):
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autenticado'}), 401
    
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

@app.route('/api/historico/<numero>')
def get_historico(numero):
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autenticado'}), 401
    
    num_norm = normalizar_numero(numero)
    
    if current_user.tipo == 'aluno':
        if not current_user.aluno_numero or num_norm != current_user.aluno_numero:
            return jsonify({'success': False, 'erro': 'Sem permissão'}), 403
    
    transacoes = Transacao.query.filter_by(aluno_numero=num_norm).order_by(Transacao.data.desc()).limit(20).all()
    return jsonify([{'descricao': t.descricao, 'valor': t.valor, 'data': t.data.isoformat()} for t in transacoes])

@app.route('/api/ranking')
def get_ranking():
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autenticado'}), 401
    alunos = Aluno.query.order_by(Aluno.xp.desc()).limit(10).all()
    return jsonify([{'nome': a.nome, 'xp': a.xp} for a in alunos])

@app.route('/api/comprar', methods=['POST'])
def comprar():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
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

@app.route('/api/carregar', methods=['POST'])
def carregar():
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autorizado'}), 403
    
    dados = request.json
    num_norm = normalizar_numero(dados.get('numero'))
    
    # Admin pode carregar qualquer conta; aluno só pode carregar a sua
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

@app.route('/api/transferir', methods=['POST'])
def transferir():
    if not current_user.is_authenticated:
        return jsonify({'success': False, 'erro': 'Não autorizado'}), 403
    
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

@app.route('/api/cadastrar_aluno', methods=['POST'])
def cadastrar_aluno():
    if not current_user.is_authenticated or current_user.tipo != 'admin':
        return jsonify({'success': False, 'erro': 'Acesso negado'}), 403
    
    try:
        dados = request.json
        numero = dados.get('numero', '').strip().lower()
        nome = dados.get('nome', '').strip()
        turma = dados.get('turma', '').strip()
        curso = dados.get('curso', '').strip()
        
        if not numero or not nome:
            return jsonify({'success': False, 'erro': 'Número e nome são obrigatórios'}), 400
        
        if numero.isdigit():
            numero = 'a' + numero
        
        if Aluno.query.get(numero):
            return jsonify({'success': False, 'erro': f'Aluno {numero} já existe!'}), 400
        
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

@app.route('/api/mensagens/<canal>')
def get_mensagens_canal(canal):
    if not current_user.is_authenticated:
        return jsonify([])
    
    if canal not in ['geral', 'alunos', 'professores', 'livre']:
        return jsonify({'erro': 'Canal inválido'}), 400
    
    if canal == 'alunos' and current_user.tipo != 'aluno' and current_user.tipo != 'admin':
        return jsonify({'erro': 'Não tens permissão'}), 403
    if canal == 'professores' and current_user.tipo not in ['professor', 'diretor', 'admin']:
        return jsonify({'erro': 'Não tens permissão'}), 403
    
    mensagens = Mensagem.query.filter_by(canal=canal).order_by(Mensagem.data.asc()).limit(100).all()
    return jsonify([{
        'id': m.id,
        'autor_nome': m.autor_nome,
        'autor_tipo': m.autor_tipo,
        'texto': m.texto,
        'data': m.data.isoformat()
    } for m in mensagens])

# ==========================================
# SOCKET.IO - CHAT
# ==========================================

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
        print(f"📢 {current_user.nome} entrou no canal: {canal}")

@socketio.on('chat_message')
def handle_chat_message(data):
    if not current_user.is_authenticated:
        emit('erro', {'mensagem': 'Precisas de estar logado'}, to=request.sid)
        return
    
    canal = data.get('canal')
    texto = data.get('texto', '').strip()
    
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
        autor_turma=current_user.turma,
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

# ==========================================
# INICIAR SERVIDOR
# ==========================================

if __name__ == '__main__':
    with app.app_context():
        init_db()
    
    print("=" * 50)
    print("🚀 CARTEIRA ESCOLAR EPC - VERSÃO FINAL")
    print("=" * 50)
    print("🔐 Admin: admin@epc.pt / admin123")
    print("🔐 Diretor: d1001 / d1001")
    print("🔐 Professores: p1002 / p1002, p1003 / p1003...")
    print("🔐 Alunos: a4733 / a4733, a4755 / a4755...")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)