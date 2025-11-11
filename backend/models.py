from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(128), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(256), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(50))
    phone = db.Column(db.String(50))
    blood_group = db.Column(db.String(10))
    medical_conditions = db.Column(db.String(512))
    allergies = db.Column(db.String(512))
    is_pregnant = db.Column(db.Boolean, default=False)
    has_diabetes = db.Column(db.Boolean, default=False)
    has_heart_disease = db.Column(db.Boolean, default=False)
    has_kidney_disease = db.Column(db.Boolean, default=False)
    has_liver_disease = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Medicine(db.Model):
    __tablename__ = 'medicines'
    id = db.Column(db.Integer, primary_key=True)
    barcode = db.Column(db.String(128), unique=True, nullable=False)
    name = db.Column(db.String(256), nullable=False)
    dosage = db.Column(db.String(128))
    purpose = db.Column(db.String(512))
    precautions = db.Column(db.String(1024))

class Caution(db.Model):
    __tablename__ = 'cautions'
    id = db.Column(db.Integer, primary_key=True)
    barcode = db.Column(db.String(128), db.ForeignKey('medicines.barcode'), nullable=False)
    user_name = db.Column(db.String(128))
    caution_text = db.Column(db.String(1024))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Admin(db.Model):
    __tablename__ = 'admin'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(128), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)  # for demo store plaintext (not secure)
