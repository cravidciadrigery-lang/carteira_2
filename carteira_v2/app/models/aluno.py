from app import db
import hashlib

class Aluno(db.Model):
    __tablename__ = 'alunos'
    numero = db.Column(db.String(20), primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    turma = db.Column(db.String(10))
    curso = db.Column(db.String(100))
    saldo = db.Column(db.Float, default=0)
    nivel = db.Column(db.Integer, default=1)
    xp = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=0)
    password_hash = db.Column(db.String(200))
