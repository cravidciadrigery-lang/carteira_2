from app import db
from datetime import datetime

class Mensagem(db.Model):
    __tablename__ = 'mensagens'
    
    id = db.Column(db.Integer, primary_key=True)
    canal = db.Column(db.String(50))
    autor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    autor_nome = db.Column(db.String(100))
    autor_tipo = db.Column(db.String(20))
    texto = db.Column(db.String(500))
    data = db.Column(db.DateTime, default=datetime.utcnow)
