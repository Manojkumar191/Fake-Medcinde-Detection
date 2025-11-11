Fake Medicine Detection System - Backend

This folder contains a Flask backend and an ML training script.

Quick setup (Windows PowerShell):

1) Create and activate a Python virtual env (optional but recommended)

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2) Install dependencies

```powershell
pip install -r requirements.txt
```

3) Initialize the database (creates sample admin and medicine)

```powershell
python db_init.py
```

4) Train the ML model (creates `ml/side_effect_model.pkl`)

```powershell
python ml\train_model.py
```

5) Run the Flask app

```powershell
python app.py
```

The server will listen on port 5000. From your phone emulator, point the Flutter app to your laptop's local IP, for example: `http://192.168.1.100:5000/verify`.

Notes:
- The ML model is trained on synthetic data for demo purposes.
- Admin credentials default to admin/admin (stored plaintext for demo only).
