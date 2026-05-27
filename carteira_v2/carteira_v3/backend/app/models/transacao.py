from app import db
from datetime import datetime

class Transacao(db.Model):
    __tablename__ = 'transacoes'
    
    id = db.Column(db.Integer, primary_key=True)
    aluno_numero = db.Column(db.String(20), db.ForeignKey('alunos.numero'))
    tipo = db.Column(db.String(20))
    valor = db.Column(db.Float)
    descricao = db.Column(db.String(200))
    categoria = db.Column(db.String(50))
    data = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'tipo': self.tipo,
            'valor': self.valor,
            'descricao': self.descricao,
            'categoria': self.categoria,
            'data': self.data.isoformat()
        }
