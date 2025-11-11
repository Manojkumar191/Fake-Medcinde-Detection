"""
Train a simple DecisionTree model on synthetic data and save it as side_effect_model.pkl
Fields used: age, condition (encoded), medicine_type (encoded), gender, has_heart_disease, has_kidney_disease

Usage:
    python train_model.py

This will create side_effect_model.pkl in the ml/ folder.
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

OUT = 'side_effect_model.pkl'

# Synthetic dataset generator with more realistic medical data
def generate_data(n=3000, random_state=42):
    np.random.seed(random_state)
    ages = np.random.randint(1, 90, size=n)
    
    # Gender: 0=Male, 1=Female
    genders = np.random.choice([0, 1], size=n)
    
    # Medical conditions: 0-none, 1-diabetes, 2-hypertension, 3-heart, 4-kidney, 5-liver
    conditions = np.random.choice([0,1,2,3,4,5], size=n, p=[0.3, 0.15, 0.2, 0.15, 0.1, 0.1])
    
    # 5 medicine types (different classes of drugs)
    meds = np.random.choice([0,1,2,3,4], size=n)
    
    # Additional binary features
    has_heart = (conditions == 3).astype(int)
    has_kidney = (conditions == 4).astype(int)
    has_liver = (conditions == 5).astype(int)
    has_diabetes = (conditions == 1).astype(int)
    
    # Pregnancy (only for females)
    is_pregnant = np.zeros(n)
    female_idx = np.where(genders == 1)[0]
    fertile_age_females = female_idx[(ages[female_idx] >= 18) & (ages[female_idx] <= 45)]
    is_pregnant[fertile_age_females] = np.random.choice([0, 1], size=len(fertile_age_females), p=[0.9, 0.1])

    # Complex rule to label risk
    risk_score = np.zeros(n)
    
    # Age-based risk (elderly more at risk)
    risk_score += (ages > 65).astype(int) * 1.5
    risk_score += ((ages >= 50) & (ages <= 65)).astype(int) * 0.5
    
    # Condition-based risk
    risk_score += has_heart * 2
    risk_score += has_kidney * 1.5
    risk_score += has_liver * 1.5
    risk_score += has_diabetes * 1
    
    # Medicine interactions
    risk_score += ((meds == 2) & (has_diabetes == 1)).astype(int) * 1.5  # Some meds bad for diabetes
    risk_score += ((meds == 3) & (has_heart == 1)).astype(int) * 2  # Some meds bad for heart
    risk_score += ((meds == 4) & (has_kidney == 1)).astype(int) * 2  # Some meds bad for kidneys
    
    # Pregnancy risk
    risk_score += is_pregnant * 2
    
    # Add some noise
    risk_score += (np.random.rand(n) > 0.8).astype(int) * 0.5
    
    # Labels: 0 = Safe, 1 = Risky
    labels = (risk_score >= 2).astype(int)

    df = pd.DataFrame({
        'age': ages,
        'gender': genders,
        'condition': conditions,
        'medicine_type': meds,
        'has_heart_disease': has_heart,
        'has_kidney_disease': has_kidney,
        'has_liver_disease': has_liver,
        'has_diabetes': has_diabetes,
        'is_pregnant': is_pregnant,
        'label': labels
    })
    return df


def train_and_save(out_path=OUT):
    df = generate_data()
    X = df[['age', 'gender', 'condition', 'medicine_type', 'has_heart_disease', 
            'has_kidney_disease', 'has_liver_disease', 'has_diabetes', 'is_pregnant']]
    y = df['label']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=1)

    clf = DecisionTreeClassifier(max_depth=8, random_state=1)
    clf.fit(X_train, y_train)
    score = clf.score(X_test, y_test)
    print(f'Test accuracy: {score:.3f}')
    
    # Print feature importances
    feature_names = X.columns.tolist()
    importances = clf.feature_importances_
    print('\nFeature Importances:')
    for name, importance in sorted(zip(feature_names, importances), key=lambda x: x[1], reverse=True):
        print(f'  {name}: {importance:.3f}')

    joblib.dump(clf, out_path)
    print(f'\nSaved model to {out_path}')

if __name__ == '__main__':
    out = os.path.join(os.path.dirname(__file__), OUT)
    train_and_save(out)
