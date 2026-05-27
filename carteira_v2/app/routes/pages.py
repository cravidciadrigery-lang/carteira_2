from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

bp = Blueprint('pages', __name__, url_prefix='/')

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/aluno')
@login_required
def aluno_dashboard():
    return render_template('aluno_dashboard.html')

@bp.route('/admin')
@login_required
def admin_dashboard():
    if current_user.tipo != 'admin':
        return redirect(url_for('pages.aluno_dashboard'))
    return render_template('admin_dashboard.html')

@bp.route('/definicoes')
@login_required
def definicoes():
    return render_template('definicoes.html')
