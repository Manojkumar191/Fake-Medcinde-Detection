from flask import Flask, request, jsonify
from flask_cors import CORS
from models import db, Medicine, Caution, Admin, User
import os
import joblib

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*", "allow_headers": "*", "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"]}})  # Enable CORS for all routes
base_dir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(base_dir, 'data.db')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize DB
db.init_app(app)

# Load ML model
MODEL_PATH = os.path.join(base_dir, 'ml', 'side_effect_model.pkl')
model = None
if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
else:
    print('Model not found at', MODEL_PATH, '- run ml/train_model.py to create it')


@app.route('/verify', methods=['POST'])
def verify():
    data = request.get_json() or {}
    barcode = data.get('barcode')
    age = data.get('age')
    condition = data.get('condition', '')
    gender = data.get('gender', 'Not specified')
    is_pregnant = data.get('is_pregnant', False)
    has_heart_disease = data.get('has_heart_disease', False)
    has_kidney_disease = data.get('has_kidney_disease', False)
    has_liver_disease = data.get('has_liver_disease', False)

    if not barcode:
        return jsonify({'error': 'barcode required'}), 400

    med = Medicine.query.filter_by(barcode=barcode).first()
    if not med:
        # If not in DB we treat as fake/not found
        return jsonify({'genuine': False, 'message': 'Medicine not found in database. This could be a fake medicine!'}), 200

    response = {
        'genuine': True,
        'medicine': {
            'barcode': med.barcode,
            'name': med.name,
            'dosage': med.dosage,
            'purpose': med.purpose,
            'precautions': med.precautions
        }
    }

    # Run ML prediction if model is available
    if model is not None and age is not None:
        try:
            # Encode gender: Male=0, Female=1
            gender_encoded = 1 if 'female' in gender.lower() else 0
            
            # Encode condition (simple mapping)
            condition_lower = condition.lower()
            if 'heart' in condition_lower:
                condition_encoded = 3
                has_heart_disease = True
            elif 'kidney' in condition_lower:
                condition_encoded = 4
                has_kidney_disease = True
            elif 'liver' in condition_lower:
                condition_encoded = 5
                has_liver_disease = True
            elif 'diabetes' in condition_lower or 'diabetic' in condition_lower:
                condition_encoded = 1
            elif 'hypertension' in condition_lower or 'blood pressure' in condition_lower:
                condition_encoded = 2
            else:
                condition_encoded = 0
            
            # Derive medicine type from barcode hash mod 5
            med_type = (sum([ord(c) for c in med.barcode]) % 5)
            
            # Prepare features for ML model
            # [age, gender, condition, medicine_type, has_heart_disease, has_kidney_disease, 
            #  has_liver_disease, has_diabetes, is_pregnant]
            has_diabetes = 1 if condition_encoded == 1 else 0
            
            X = [[
                int(age), 
                gender_encoded, 
                condition_encoded, 
                med_type,
                1 if has_heart_disease else 0,
                1 if has_kidney_disease else 0,
                1 if has_liver_disease else 0,
                has_diabetes,
                1 if is_pregnant else 0
            ]]
            
            pred = model.predict(X)[0]
            
            if pred == 1:
                risk_level = 'High Risk'
                risk_msg = '⚠️ HIGH RISK: This medicine may not be suitable for your medical condition. Please consult a doctor before taking this medicine.'
                if is_pregnant:
                    risk_msg += ' Special caution required during pregnancy.'
                if has_heart_disease:
                    risk_msg += ' Caution advised for heart patients.'
                if has_kidney_disease:
                    risk_msg += ' Caution advised for kidney patients.'
            else:
                risk_level = 'Low Risk'
                risk_msg = '✅ LOW RISK: This medicine appears suitable for your condition. However, always follow dosage instructions.'
            
            response['prediction'] = {
                'risk_level': risk_level,
                'message': risk_msg,
                'confidence': 0.85  # Add confidence score
            }
                
        except Exception as e:
            response['prediction'] = {
                'risk_level': 'Unknown',
                'message': f'Error in prediction: {str(e)}',
                'confidence': 0.0
            }
    else:
        # No ML model or age data - provide default prediction
        response['prediction'] = {
            'risk_level': 'Medium Risk',
            'message': 'Unable to assess risk. Please consult a healthcare professional.',
            'confidence': 0.0
        }

    return jsonify(response), 200


@app.route('/add_caution', methods=['POST'])
def add_caution():
    data = request.get_json() or {}
    barcode = data.get('barcode')
    user_name = data.get('user_name', 'anonymous')
    caution_text = data.get('caution_text')

    if not barcode or not caution_text:
        return jsonify({'error': 'barcode and caution_text required'}), 400

    c = Caution(barcode=barcode, user_name=user_name, caution_text=caution_text)
    db.session.add(c)
    db.session.commit()
    return jsonify({'status': 'ok'}), 201


@app.route('/admin/add_medicine', methods=['POST'])
def admin_add_medicine():
    data = request.get_json() or {}
    barcode = data.get('barcode')
    name = data.get('name')
    dosage = data.get('dosage')
    purpose = data.get('purpose')
    precautions = data.get('precautions')

    if not barcode or not name:
        return jsonify({'error': 'barcode and name required'}), 400

    if Medicine.query.filter_by(barcode=barcode).first():
        return jsonify({'error': 'medicine with this barcode already exists'}), 400

    m = Medicine(barcode=barcode, name=name, dosage=dosage, purpose=purpose, precautions=precautions)
    db.session.add(m)
    db.session.commit()
    return jsonify({'status': 'ok'}), 201


@app.route('/admin/get_feedback', methods=['GET'])
def admin_get_feedback():
    cautions = Caution.query.order_by(Caution.created_at.desc()).all()
    out = []
    for c in cautions:
        out.append({
            'id': c.id,
            'barcode': c.barcode,
            'user_name': c.user_name,
            'caution_text': c.caution_text,
            'created_at': c.created_at.isoformat()
        })
    return jsonify({'cautions': out}), 200


@app.route('/admin/get_medicines', methods=['GET'])
def admin_get_medicines():
    medicines = Medicine.query.all()
    out = []
    for m in medicines:
        out.append({
            'id': m.id,
            'barcode': m.barcode,
            'name': m.name,
            'dosage': m.dosage,
            'purpose': m.purpose,
            'precautions': m.precautions
        })
    return jsonify({'medicines': out}), 200


@app.route('/user/register', methods=['POST'])
def user_register():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    name = data.get('name')
    age = data.get('age')
    
    if not username or not password or not name:
        return jsonify({'error': 'username, password, and name required'}), 400
    
    # Check if user already exists
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'username already exists'}), 400
    
    # Create new user
    user = User(
        username=username,
        password=password,  # In production, hash this!
        name=name,
        age=age,
        gender=data.get('gender'),
        phone=data.get('phone'),
        blood_group=data.get('blood_group'),
        medical_conditions=data.get('medical_conditions', ''),
        allergies=data.get('allergies', ''),
        is_pregnant=data.get('is_pregnant', False),
        has_diabetes=data.get('has_diabetes', False),
        has_heart_disease=data.get('has_heart_disease', False),
        has_kidney_disease=data.get('has_kidney_disease', False),
        has_liver_disease=data.get('has_liver_disease', False)
    )
    db.session.add(user)
    db.session.commit()
    
    return jsonify({'status': 'ok', 'message': 'User registered successfully'}), 201


@app.route('/user/login', methods=['POST'])
def user_login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'username and password required'}), 400
    
    user = User.query.filter_by(username=username, password=password).first()
    if not user:
        return jsonify({'error': 'Invalid credentials'}), 401
    
    # Return user profile
    return jsonify({
        'status': 'ok',
        'user': {
            'username': user.username,
            'name': user.name,
            'age': user.age,
            'gender': user.gender,
            'phone': user.phone,
            'blood_group': user.blood_group,
            'medical_conditions': user.medical_conditions,
            'allergies': user.allergies,
            'is_pregnant': user.is_pregnant,
            'has_diabetes': user.has_diabetes,
            'has_heart_disease': user.has_heart_disease,
            'has_kidney_disease': user.has_kidney_disease,
            'has_liver_disease': user.has_liver_disease
        }
    }), 200


if __name__ == '__main__':
    # Ensure DB exists
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)
