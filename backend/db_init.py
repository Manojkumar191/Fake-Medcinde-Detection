from flask import Flask
from models import db, Medicine, Admin, User
import os

app = Flask(__name__)
base_dir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(base_dir, 'data.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()
    print('Database tables created: medicines, admin, users, cautions')
    
    # Create a default admin if not exists
    if not Admin.query.filter_by(username='admin').first():
        a = Admin(username='admin', password='admin')
        db.session.add(a)
        db.session.commit()
        print('Created default admin: admin/admin')
    else:
        print('Admin already exists')

    # Add a sample medicine if none
    if not Medicine.query.first():
        m = Medicine(barcode='123456789012', name='Paracetamol', dosage='500mg', purpose='Pain relief', precautions='Do not exceed 4g per day')
        db.session.add(m)
        db.session.commit()
        print('Added sample medicine')

print('DB init completed, database at', db_path)
