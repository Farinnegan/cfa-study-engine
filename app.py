from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import os

app = Flask(__name__, static_folder='.')

# Use SQLite locally, PostgreSQL on Render
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///cfa.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class UserProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(100), unique=True, nullable=False)
    xp = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=0)
    last_study = db.Column(db.Date)
    daily_count = db.Column(db.Integer, default=0)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/sync', methods=['POST'])
def sync():
    data = request.json
    user = UserProgress.query.filter_by(user_id=data.get('user_id')).first()
    
    if not user:
        user = UserProgress(user_id=data['user_id'])
        db.session.add(user)
    
    today = datetime.now().date()
    
    # Streak logic
    if user.last_study:
        if user.last_study == today - timedelta(days=1):
            user.streak += 1
        elif user.last_study != today:
            user.streak = 0
    
    user.xp += data.get('session_xp', 0)
    user.last_study = today
    user.daily_count = data.get('daily_count', 0)
    db.session.commit()
    
    return jsonify({
        'xp': user.xp,
        'streak': user.streak,
        'daily_completed': user.daily_count
    })

@app.route('/api/stats/<user_id>')
def get_stats(user_id):
    user = UserProgress.query.filter_by(user_id=user_id).first()
    if not user:
        return jsonify({'xp': 0, 'streak': 0})
    return jsonify({
        'xp': user.xp,
        'streak': user.streak,
        'last_study': user.last_study.isoformat() if user.last_study else None
    })

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)