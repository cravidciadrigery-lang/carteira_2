from app import create_app, socketio, db
from app.models.user import User
from app.models.aluno import Aluno
from app.models.transacao import Transacao
from app.models.mensagem import Mensagem
from app.models.turma import Turma
from app.models.curso import Curso
import hashlib
from datetime import datetime

app = create_app()

def init_db():
    """Inicializa a base de dados com dados de exemplo."""
    with app.app_context():
        db.create_all()
        
        if Aluno.query.count() == 0:
            # Alunos
            alunos = [
                ('a4733', 'Ciadrigery Cravid', '12', 'IG025 - Informática de Gestão', 15.50),
                ('a4755', 'Renato Gonçalves', '12', 'IG025 - Informática de Gestão', 12.00),
                ('a4802', 'Norberto Cardoso', '12', 'GPSI023 - Gestão e Programação', 20.00),
                ('a4806', 'Áurea Melo', '9', 'CP022 - Cozinha', 18.00),
                ('a4807', 'Nelson Alves', '12', 'IG025 - Informática de Gestão', 14.00),
            ]
            for num, nome, turma, curso, saldo in alunos:
                aluno = Aluno(
                    numero=num, nome=nome, turma=turma, curso=curso,
                    saldo=saldo, xp=int(saldo*5),
                    password_hash=hashlib.sha256(num.encode()).hexdigest()
                )
                db.session.add(aluno)
                
                email = f"{num}@aluno.epc.pt"
                if not User.query.filter_by(email=email).first():
                    user = User(
                        email=email, nome=nome, tipo='aluno',
                        turma=turma, aluno_numero=num,
                        password_hash=hashlib.sha256(num.encode()).hexdigest()
                    )
                    db.session.add(user)
            
            # Admin
            if not User.query.filter_by(email='admin@epc.pt').first():
                admin = User(
                    email='admin@epc.pt', nome='Administrador Cantina',
                    tipo='admin', password_hash=hashlib.sha256('admin123'.encode()).hexdigest()
                )
                db.session.add(admin)
            
            db.session.commit()
            print("✅ Base de dados inicializada com dados de exemplo!")

if __name__ == '__main__':
    init_db()
    print("=" * 50)
    print("🚀 CARTEIRA ESCOLAR EPC - VERSÃO MODULAR")
    print("=" * 50)
    print("🔐 Admin: admin@epc.pt / admin123")
    print("🔐 Aluno: a4733 / a4733")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
