from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from google.oauth2 import id_token # run python3 -m pip install google-auth
from google.auth.transport import requests
from dotenv import load_dotenv # run python3 -m pip install python-dotenv
from datetime import datetime
load_dotenv()
import os
import psycopg # run python3 -m pip install "psycopg[binary]"
from psycopg.rows import dict_row 

app = Flask(__name__)

app.secret_key = os.environ["FLASK_SECRET_KEY"]

@app.route("/")
def index():
    return render_template("index.html")

CLIENT_ID = "467446766677-v3l6bu8o7cp1mpni5o60c8srr6stb6cd.apps.googleusercontent.com"

exception_emails = [
    "deyarjun99@gmail.com", "bretxhuang@gmail.com"
]

dev_emails = [
    "deyarjun99@gmail.com", "bretxhuang@gmail.com", "arjun.dey27@trinityschoolnyc.org", "bret.huang29@trinityschoolnyc.org", "asher.mcclung28@trinityschoolnyc.org"
]

game_start_dates = {
    2024: "2024-04-03 10:40",
    2025: "2025-04-01 10:40",
    2026: "2026-04-08 10:45",
    2027: None
}

total_agents = {
    2024: 461,
    2025: 475,
    2026: 469,
    2027: None
}

def get_db():
    db = psycopg.connect(
        os.environ["DATABASE_URL"],
        row_factory=dict_row
    )
    return db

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

def is_dev():
    return session.get("authenticated") and session.get("email") in dev_emails

@app.context_processor
def inject_dev_access():
    return {"is_dev": is_dev()}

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
    if not is_dev():
        return redirect("/")

    db = get_db()

    agents = db.execute("""
        SELECT id, name
        FROM agents
        ORDER BY name
    """).fetchall()

    db.close()

    return render_template("devpage.html", agents=agents)

@app.route("/dev/add", methods=["GET", "POST"])
def add_agent():
    if not is_dev():
        return redirect("/")

    if request.method == "POST":
        name = request.form["name"]
        dedication = float(request.form["dedication_value"])

        db = get_db()

        # agent name
        cursor = db.execute("""
            INSERT INTO agents (name)
            VALUES (%s)
            RETURNING id
        """, (name,))

        agent_id = cursor.fetchone()["id"]

        # dedication for spider chart
        db.execute("""
            INSERT INTO stats (agent_id, dedication)
            VALUES (%s, %s)
            ON CONFLICT (agent_id)
            DO UPDATE SET dedication = EXCLUDED.dedication
        """, (agent_id, dedication))

        # get season data
        for i in range(1, 5):
            year = request.form.get("year" + str(i))

            if not year:
                continue

            year = int(year)
            placement = request.form.get("placement" + str(i))
            tagged_by = request.form.get("tagged_by" + str(i))
            tagged_on = request.form.get("tagged_on" + str(i))
            people_tagged = request.form.get("people_tagged" + str(i))

            db.execute("""
                INSERT INTO years (year)
                VALUES (%s)
                ON CONFLICT (year) DO NOTHING
            """, (year,))

            year_id = db.execute("""
                SELECT id FROM years WHERE year = %s
            """, (year,)).fetchone()["id"]

            db.execute("""
                INSERT INTO agent_years
                (agent_id, year_id, placement, tagged_by, tagged_on)
                VALUES (%s, %s, %s, %s, %s)
            """, (agent_id, year_id, placement or None, tagged_by or None, tagged_on or None))

            if people_tagged:
                for person in people_tagged.splitlines():
                    person = person.strip()

                    if person:
                        db.execute("""
                            INSERT INTO tags (year_id, agent_id, target_name)
                            VALUES (%s, %s, %s)
                        """, (year_id, agent_id, person))

        db.commit() 
        db.close()

        return redirect("/dev")

    return render_template("add_agents.html")

@app.route("/dev/edit", methods=["GET", "POST"])
def search_agent():
    if not is_dev():
        return redirect("/")

    if request.method == "POST":
        agent_name = request.form["agent_name"]

        db = get_db()

        agent = db.execute("""
            SELECT name
            FROM agents
            WHERE name = %s
        """, (agent_name,)).fetchone()

        db.close()

        if not agent:
            return render_template("search_agent.html", error="Agent not found.")

        return redirect(url_for("edit_agent", agent_name=agent["name"]))

    return render_template("search_agent.html")

@app.route("/dev/edit/<path:agent_name>", methods=["GET", "POST"])
def edit_agent(agent_name):
    if not is_dev():
        return redirect("/")

    db = get_db()

    agent = db.execute("""
        SELECT agents.id, agents.name, stats.dedication
        FROM agents
        LEFT JOIN stats ON agents.id = stats.agent_id
        WHERE agents.name = %s
    """, (agent_name,)).fetchone()

    if not agent:
        db.close()
        return "Agent not found", 404

    agent_id = agent["id"]

    if request.method == "POST":
        name = request.form["name"]
        dedication = float(request.form["dedication_value"])

        try:
            # Update agent name
            db.execute("""
                UPDATE agents
                SET name = %s
                WHERE id = %s
            """, (name, agent_id))

            # Update dedication
            db.execute("""
                INSERT INTO stats (agent_id, dedication)
                VALUES (%s, %s)
                ON CONFLICT (agent_id)
                DO UPDATE SET dedication = EXCLUDED.dedication
            """, (agent_id, dedication))

            # Delete old info
            db.execute("""
                DELETE FROM tags WHERE agent_id = %s
            """, (agent_id,))

            db.execute("""
                DELETE FROM agent_years WHERE agent_id = %s
            """, (agent_id,))

            # Get year data
            for i in range(1, 5):
                year = request.form.get("year" + str(i))

                if not year:
                    continue

                year = int(year)
                placement = request.form.get("placement" + str(i))
                tagged_by = request.form.get("tagged_by" + str(i))
                tagged_on = request.form.get("tagged_on" + str(i))
                people_tagged = request.form.get("people_tagged" + str(i))

                db.execute("""
                    INSERT INTO years (year)
                    VALUES (%s)
                    ON CONFLICT (year) DO NOTHING
                """, (year,))

                year_id = db.execute("""
                    SELECT id FROM years WHERE year = %s
                """, (year,)).fetchone()["id"]

                db.execute("""
                    INSERT INTO agent_years
                    (agent_id, year_id, placement, tagged_by, tagged_on)
                    VALUES (%s, %s, %s, %s, %s)
                """, (agent_id, year_id, placement or None, tagged_by or None, tagged_on or None))

                if people_tagged:
                    for person in people_tagged.splitlines():
                        person = person.strip()

                        if person:
                            db.execute("""
                                INSERT INTO tags (year_id, agent_id, target_name)
                                VALUES (%s, %s, %s)
                            """, (year_id, agent_id, person))

            db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

        return redirect("/dev")

    # Get existing year information
    year_rows = db.execute("""
        SELECT years.id AS year_id,
               years.year,
               agent_years.placement,
               agent_years.tagged_by,
               agent_years.tagged_on
        FROM agent_years
        JOIN years ON agent_years.year_id = years.id
        WHERE agent_years.agent_id = %s
        ORDER BY years.year
    """, (agent_id,)).fetchall()

    years_data = []

    year_titles = [
        "Freshman Year",
        "Sophomore Year",
        "Junior Year",
        "Senior Year"
    ]

    for i in range(4):
        if i < len(year_rows):
            year_info = year_rows[i]

            tags = db.execute("""
                SELECT target_name
                FROM tags
                WHERE agent_id = %s AND year_id = %s
            """, (agent_id, year_info["year_id"])).fetchall()

            people_tagged = "\n".join(
                tag["target_name"] for tag in tags
            )

            years_data.append({
                "number": i + 1,
                "title": year_titles[i],
                "year": year_info["year"],
                "placement": year_info["placement"] or "",
                "tagged_by": year_info["tagged_by"] or "",
                "tagged_on": year_info["tagged_on"] or "",
                "people_tagged": people_tagged
            })

        else:
            years_data.append({
                "number": i + 1,
                "title": year_titles[i],
                "year": "",
                "placement": "",
                "tagged_by": "",
                "tagged_on": "",
                "people_tagged": ""
            })

    db.close()

    return render_template(
        "edit_agents.html",
        agent=agent,
        years_data=years_data
    )

@app.route("/dev/remove/<path:agent_name>", methods=["POST"])
def remove_agent(agent_name):
    if not is_dev():
        return redirect("/")

    db = get_db()

    agent = db.execute("""
        SELECT id
        FROM agents
        WHERE name = %s
    """, (agent_name,)).fetchone()

    if not agent:
        db.close()
        return "Agent not found", 404

    agent_id = agent["id"]

    db.execute("DELETE FROM tags WHERE agent_id = %s", (agent_id,))
    db.execute("DELETE FROM agent_years WHERE agent_id = %s", (agent_id,))
    db.execute("DELETE FROM stats WHERE agent_id = %s", (agent_id,))
    db.execute("DELETE FROM agents WHERE id = %s", (agent_id,))

    db.commit()
    db.close()

    return redirect("/dev")

@app.route("/player")
def player():
    if not session.get("authenticated"):
        return redirect("/")

    return render_template("player.html")

@app.route("/agents")
def agents():
    if not session.get("authenticated"):
        return redirect("/")

    db = get_db()

    agents = db.execute("""
        SELECT id, name
        FROM agents
        ORDER BY name
    """).fetchall()

    db.close()

    return render_template("agents.html", agents=agents)

@app.route("/agents/<path:agent_name>")
def agent_profile(agent_name):
    if not session.get("authenticated"):
        return redirect("/")

    db = get_db()

    agent = db.execute("""
        SELECT agents.id, agents.name, stats.dedication
        FROM agents
        LEFT JOIN stats ON agents.id = stats.agent_id
        WHERE agents.name = %s
    """, (agent_name,)).fetchone()

    if not agent:
        db.close()
        return "Agent not found", 404

    agent_id = agent["id"]

    year_rows = db.execute("""
        SELECT years.id AS year_id,
               years.year,
               agent_years.placement,
               agent_years.tagged_by,
               agent_years.tagged_on
        FROM agent_years
        JOIN years ON agent_years.year_id = years.id
        WHERE agent_years.agent_id = %s
        ORDER BY years.year
    """, (agent_id,)).fetchall()

    years_data = []

    for year in year_rows:
        tags = db.execute("""
            SELECT target_name
            FROM tags
            WHERE agent_id = %s AND year_id = %s
        """, (agent_id, year["year_id"])).fetchall()

        people_tagged = []

        tagged_on_formatted = None

        if year["tagged_on"]:
            tagged_on_formatted = datetime.strptime(
                year["tagged_on"], "%Y-%m-%dT%H:%M"
            ).strftime("%m/%d/%Y, %I:%M %p")

        for tag in tags:
            people_tagged.append(tag["target_name"])

        survival_time = None

        if year["tagged_on"] and game_start_dates.get(year["year"]):
            start = datetime.strptime(
                game_start_dates[year["year"]], "%Y-%m-%d %H:%M"
            )
            end = datetime.strptime(
                year["tagged_on"], "%Y-%m-%dT%H:%M"
            )

            total_seconds = int((end - start).total_seconds())

            days = total_seconds // 86400
            hours = (total_seconds % 86400) // 3600
            minutes = (total_seconds % 3600) // 60

            survival_time = f"{days}d {hours}h {minutes}m"

        years_data.append({
            "year": year["year"],
            "placement": year["placement"],
            "tagged_by": year["tagged_by"],
            "tagged_on": year["tagged_on"],
            "tagged_on_formatted": tagged_on_formatted,
            "total_agents": total_agents.get(year["year"]),
            "people_tagged": people_tagged,
            "survival_time": survival_time
        })

    db.close()

    return render_template(
        "agent_profile.html",
        agent=agent,
        years_data=years_data
    )

@app.route("/my-profile")
def my_profile():
    if not session.get("authenticated"):
        return redirect("/")

    name = session["name"]

    db = get_db()

    agent = db.execute("""
        SELECT name
        FROM agents
        WHERE name = %s
    """, (name,)).fetchone()

    db.close()

    if not agent:
        return "Your account doesn't have an agent profile yet.", 404

    return redirect(url_for("agent_profile", agent_name=agent["name"]))

@app.route("/years")
def years():
    return render_template("years.html")

@app.route("/compare")
def compare():
    return render_template("compare.html")

if __name__ == "__main__":
    app.run(port=3000, debug=True)
