from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from google.oauth2 import id_token # run python3 -m pip install google-auth
from google.auth.transport import requests
from dotenv import load_dotenv # run python3 -m pip install python-dotenv
load_dotenv()

import os
import sqlite3 

app = Flask(__name__)

app.secret_key = os.environ["FLASK_SECRET_KEY"]

@app.route("/")
def index():
    return render_template("index.html")

CLIENT_ID = "467446766677-v3l6bu8o7cp1mpni5o60c8srr6stb6cd.apps.googleusercontent.com"

exception_emails = [
    "deyarjun99@gmail.com", "bretxhuang@gmail.com"
]

def get_db():
    folder = os.path.dirname(os.path.abspath(__file__))
    database_path = os.path.join(folder, "database.db")
    
    db = sqlite3.connect(database_path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db

def initialize_db():
    folder = os.path.dirname(os.path.abspath(__file__))
    schema_path = os.path.join(folder, "schema.sql")

    db = get_db()

    with open(schema_path, "r") as file:
            db.executescript(file.read())
    
    db.close()

def verify(token):
    try:
        payload = id_token.verify_oauth2_token(token, requests.Request(), CLIENT_ID)
        email = payload["email"]
        name = payload["name"]
        domain = payload.get("hd")

        if not payload.get("email_verified"):
            return None

        if domain != "trinityschoolnyc.org" and email not in exception_emails:
            return None

        print("Hello, " + name + "!")
        print("Email: " + email)
        return payload

    except ValueError:
        return None

@app.route("/verify", methods=["POST"])
def verify_user():
    token = request.json.get("token")
    payload = verify(token)

    if not payload:
        return jsonify({"message": "Access denied. Use a Trinity account."}), 401

    session.clear()
    session["authenticated"] = True
    session["google_sub"] = payload["sub"] # Google account identifier
    session["email"] = payload["email"]
    session["name"] = payload["name"]

    return jsonify({"message": "Access granted. Welcome to the Grapevine."})

@app.route("/home")
def home():
    if not session.get("authenticated"):
        return redirect("/")

    return render_template("home.html")


@app.route("/dev")
def devpage():
    if not session.get("authenticated"):
        return redirect("/")

    db = get_db()

    agents = db.execute("""
        SELECT agents.id, agents.name, stats.dedication
        FROM agents
        LEFT JOIN stats ON agents.id = stats.agent_id
    """).fetchall()

    db.close()

    return render_template("devpage.html", agents=agents)

@app.route("/dev/add", methods=["GET", "POST"])
def add_agent():
    if not session.get("authenticated"):
        return redirect("/")

    if request.method == "POST":
        name = request.form["name"]
        year = int(request.form["year"])
        placement = request.form["placement"]
        dedication = float(request.form["dedication_value"])

        db = get_db()
        cursor = db.execute("""
            INSERT INTO agents (name)
            VALUES (?)
        """, (name,))

        agent_id = cursor.lastrowid

        db.execute("""
            INSERT INTO years (year)
            VALUES (?)
        """, (year,))

        year_id = db.execute("""
            SELECT id FROM years WHERE year = ?
        """, (year,)).fetchone()["id"]

        db.execute("""
            INSERT INTO agent_years (agent_id, year_id, placement)
            VALUES (?, ?, ?)
        """, (agent_id, year_id, placement or None))

        db.execute("""
            INSERT INTO stats (agent_id, year_id, dedication)
            VALUES (?, ?, ?)
        """, (agent_id, year_id, dedication))

        db.commit()
        db.close()

        return redirect("/dev")

    return render_template("add_agents.html")
    
@app.route("/player")
def player():
    if not session.get("authenticated"):
        return redirect("/")

    return render_template("player.html")

@app.route("/agents")
def agents():
    return render_template("agents.html")

@app.route("/years")
def years():
    return render_template("years.html")

@app.route("/compare")
def compare():
    return render_template("compare.html")

if __name__ == "__main__":
    initialize_db()
    app.run(port=3000, debug=True)
