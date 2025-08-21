# 💳 Credit Card EMI Tracker (Flask + SQLite + Chart.js)

Modern, clean web app to track your credit-card EMIs locally on Ubuntu (or any OS with Python).

## Features
- Add purchases and auto-generate monthly EMI schedule
- Mark installments as **Paid**
- Dashboard metrics
- Charts: **Paid vs Pending**, **Per-card outstanding**
- SQLite storage, Bootstrap UI

## Project Structure
```
emi_tracker/
├── app.py
├── emi_tracker.db        # auto-created at first run
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── add.html
│   └── manage.html
└── static/
    └── style.css
```

## Setup & Run
```bash
cd emi_tracker
python3 -m venv .venv
source .venv/bin/activate
pip install flask
python app.py
```
Open http://localhost:5000

## Notes
- Chart.js & Bootstrap are loaded via CDN.
- To reset data, delete `emi_tracker.db` while the server is stopped.
- For production, set a strong `app.secret_key` and disable `debug=True`.
