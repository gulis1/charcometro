from flask import Flask, render_template, redirect, url_for, request
from flask_sqlalchemy import SQLAlchemy
from werkzeug.middleware.proxy_fix import ProxyFix
import os

app = Flask(__name__)

# Middleware para asegurar que funciona detrás del proxy Nginx en /charcometro
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'charca.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    score = db.Column(db.Integer, default=0)
    is_infinite = db.Column(db.Boolean, default=False) # Nueva columna para la opción Infinito

@app.route('/')
def index():
    ranking = Member.query.order_by(Member.score.desc()).all()
    max_score = ranking[0].score if ranking and ranking[0].score > 0 else 1
    return render_template('index.html', ranking=ranking, max_score=max_score)

@app.route('/increase/<int:member_id>', methods=['POST'])
def increase_score(member_id):
    member = Member.query.get_or_404(member_id)
    member.score += 1
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/add_member', methods=['POST'])
def add_member():
    name = request.form.get('name')
    if name and name.strip():
        new_member = Member(name=name.strip(), score=0, is_infinite=False)
        db.session.add(new_member)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/edit_member/<int:member_id>', methods=['POST'])
def edit_member(member_id):
    member = Member.query.get_or_404(member_id)
    new_name = request.form.get('name')
    new_score = request.form.get('score')
    # Si el checkbox no viene en la petición POST, significa que está desmarcado
    is_infinite_checked = request.form.get('is_infinite') is not None
    
    if new_name and new_name.strip():
        member.name = new_name.strip()
    if new_score is not None:
        try:
            member.score = max(0, int(new_score))
        except ValueError:
            pass
            
    member.is_infinite = is_infinite_checked
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/remove_member/<int:member_id>', methods=['POST'])
def remove_member(member_id):
    member = Member.query.get_or_404(member_id)
    db.session.delete(member)
    db.session.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if not Member.query.first():
            db.session.add_all([
                Member(name="Capitán Renacuajo", score=10, is_infinite=False),
                Member(name="Artec Master", score=15, is_infinite=True), # Uno empieza con infinito activo
                Member(name="Froggy McFly", score=5, is_infinite=False)
            ])
            db.session.commit()
    app.run(host='0.0.0.0', port=5000)
