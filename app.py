import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from chatbot import Chatbot


def create_app(db_path=Path(__file__).parent / "chat.db", bot=None):
    app = Flask(__name__)
    bot = bot or Chatbot()

    def query(sql, args=()):
        with closing(sqlite3.connect(db_path)) as db, db:
            return db.execute(sql, args).fetchall()

    query("""CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY, session_id TEXT, message TEXT, reply TEXT,
        intent TEXT, score REAL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

    @app.get("/")
    def home():
        return send_from_directory(app.static_folder, "index.html")

    @app.post("/api/chat")
    def chat():
        data = request.get_json(silent=True)
        data = data if isinstance(data, dict) else {}
        message = str(data.get("message", "")).strip()
        if not message or len(message) > 500:
            return jsonify(error="Send a message of 1 to 500 characters."), 400
        session = str(data.get("session_id") or uuid.uuid4())
        last = query("SELECT intent FROM logs WHERE session_id=? ORDER BY id DESC LIMIT 1", (session,))
        reply, intent, score = bot.reply(message, last[0][0] if last else None)
        query("INSERT INTO logs (session_id, message, reply, intent, score) VALUES (?,?,?,?,?)",
              (session, message, reply, intent, score))
        return jsonify(reply=reply, intent=intent, score=score, session_id=session)

    @app.get("/api/history/<session_id>")
    def history(session_id):
        rows = query("SELECT message, reply, created_at FROM logs WHERE session_id=? ORDER BY id", (session_id,))
        return jsonify([dict(zip(("message", "reply", "created_at"), r)) for r in rows])

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
