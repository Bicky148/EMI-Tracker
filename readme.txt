 hello. please read and use the belwo instructions.


unzip emi_tracker_flask.zip -d emi_tracker
cd emi_tracker
python3 -m venv .venv
source .venv/bin/activate
pip install flask
python app.py
Open: http://localhost:5000

Project structure
csharp
Copy
Edit
emi_tracker/
├── app.py
├── emi_tracker.db        # auto-created on first run
├── templates/
│   ├── base.html         # layout + CDNs
│   ├── index.html        # dashboard + charts
│   ├── add.html          # add purchase form
│   └── manage.html       # mark payments
└── static/
    └── style.css         # light custom styling
