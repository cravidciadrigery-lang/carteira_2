from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, current_user
from app import db
from app.models.user import User
from app.models.aluno import Aluno
from app.core.helpers import normalizar_numero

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
            flash('Credenciais inválidas', 'danger')
    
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
            flash(f'Nova senha: {nova_senha}', 'info')
        else:
            flash('Utilizador não encontrado', 'danger')
        return redirect(url_for('auth.login'))
    return render_template('recuperar_senha.html')

@bp.route('/logout')
def logout():
    logout_user()
    flash('Sessão terminada', 'info')
    return redirect(url_for('auth.login'))
