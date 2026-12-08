# AI-Powered FAQ Chatbot
Python, NLTK, Transformers, Flask, SQLite.

## Run (Python 3.10+)
    python -m venv venv
    source venv/bin/activate      # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python app.py
Open http://localhost:5000. The first run downloads the model (internet needed).
If it cannot load, the bot falls back to NLTK keyword matching.

## Test
    python -m unittest discover -s tests -t .

## API
- POST /api/chat  {"message": "...", "session_id": "optional"}
- GET /api/history/<session_id>

## Customize
Edit data/faqs.json and restart. Logs are stored in chat.db.

## Before public deployment
Use a production server (for example, `pip install waitress`, then
`waitress-serve --call app:create_app`), and add rate limiting and a log retention policy.
