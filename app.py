from flask import Flask, request, jsonify, render_template, session, redirect, url_for, abort
from google.oauth2 import id_token # run python3 -m pip install google-auth
from google.auth.transport import requests
from dotenv import load_dotenv # run python3 -m pip install python-dotenv
from datetime import datetime, timedelta
load_dotenv()
import os
import random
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

game_end_dates = {
    2024: "2024-05-09",
    2025: "2025-05-15",
    2026: "2026-05-14",
    2027: None
}

total_agents = {
    2024: 461,
    2025: 462,
    2026: 466,
    2027: None
}

death_messages = [
    "{tagged} was shot by {tagger}",
    "{tagged} walked into a cactus while trying to escape {tagger}",
    "{tagged} walked into fire while fighting {tagger}",
    "{tagged} was squashed by {tagger}",
    "{tagged} was roasted in dragon's breath by {tagger}",
    "{tagged} drowned while trying to escape {tagger}",
    "{tagged} died from dehydration while trying to escape {tagger}",
    "{tagged} hit the ground too hard while trying to escape {tagger}",
    "{tagged} was blown up by {tagger}",
    "{tagged} was squashed by a falling anvil while fighting {tagger}",
    "{tagged} was squashed by a falling block while fighting {tagger}",
    "{tagged} was skewered by a falling stalactite while fighting {tagger}",
    "{tagged} was fireballed by {tagger}",
    "{tagged} went off with a bang while fighting {tagger}",
    "{tagged} experienced kinetic energy while trying to escape {tagger}",
    "{tagged} was frozen to death by {tagger}",
    "{tagged} died because of {tagger}",
    "{tagged} was killed while fighting {tagger}",
    "{tagged} walked into the danger zone due to {tagger}",
    "{tagged} suffocated in a wall while fighting {tagger}",
    "{tagged} was killed by {tagger} using magic",
    "{tagged} tried to swim in lava to escape {tagger}",
    "{tagged} was struck by lightning while fighting {tagger}",
    "{tagged} was killed by magic while trying to escape {tagger}",
    "{tagged} was slain by {tagger}",
    "{tagged} was burned to a crisp while fighting {tagger}",
    "{tagged} didn't want to live in the same world as {tagger}",
    "{tagged} left the confines of this world while fighting {tagger}",
    "{tagged} was obliterated by a sonically-charged shriek while trying to escape {tagger}",
    "{tagged} was speared by {tagger}",
    "{tagged} was impaled on a stalagmite while fighting {tagger}",
    "{tagged} starved to death while fighting {tagger}",
    "{tagged} was stung to death by {tagger}",
    "{tagger} showed {tagged} that not just the floor is lava",
    "{tagged} was poked to death by a sweet berry bush while trying to escape {tagger}",
    "{tagged} was killed while trying to hurt {tagger}",
    "{tagged} was pummeled by {tagger}",
    "{tagged} was impaled by {tagger}",
    "{tagged} was slain by {tagger} using a projectile",
    "{tagged} withered away while fighting {tagger}",
    "{tagged} was shot by a skull from {tagger}"
]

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

def get_agent_scores(db, agent):
    agent_id = agent["id"]

    year_rows = db.execute("""
        SELECT years.year,
            agent_years.placement,
            agent_years.tagged_on,
            agent_years.status,
            COUNT(tags.target_name) AS tag_count
        FROM agent_years
        JOIN years ON agent_years.year_id = years.id
        LEFT JOIN tags ON tags.agent_id = agent_years.agent_id
                    AND tags.year_id = agent_years.year_id
        WHERE agent_years.agent_id = %s
        GROUP BY years.id, years.year, agent_years.placement,
                agent_years.tagged_on, agent_years.status
        ORDER BY years.year
    """, (agent_id,)).fetchall()

    total_tags = 0
    total_survival_days = 0
    survival_years = 0
    years_played = 0

    best_placement = None
    best_year_tags = 0

    for year in year_rows:
        if year["status"] == "Opted Out" or year["status"] == "Retired":
            continue

        years_played += 1
        total_tags += year["tag_count"]

        if year["tag_count"] > best_year_tags:
            best_year_tags = year["tag_count"]

        if year["tagged_on"] and game_start_dates.get(year["year"]):
            start = datetime.strptime(
                game_start_dates[year["year"]], "%Y-%m-%d %H:%M"
            )
            end = datetime.strptime(
                year["tagged_on"], "%Y-%m-%dT%H:%M"
            )

            total_seconds = (end - start).total_seconds()
            total_survival_days += total_seconds / 86400
            survival_years += 1

        if year["placement"]:
            if best_placement is None or year["placement"] < best_placement:
                best_placement = year["placement"]

    # Offense
    if total_tags >= 25:
        offense = 100
    elif total_tags >= 20:
        offense = 80
    elif total_tags >= 15:
        offense = 60
    elif total_tags >= 10:
        offense = 40
    elif total_tags >= 5:
        offense = 20
    else:
        offense = 0

    # Vigilance
    average_survival = total_survival_days / survival_years if survival_years else 0

    if average_survival >= 25:
        vigilance = 100
    elif average_survival >= 20:
        vigilance = 80
    elif average_survival >= 15:
        vigilance = 60
    elif average_survival >= 10:
        vigilance = 40
    elif average_survival >= 5:
        vigilance = 20
    else:
        vigilance = 0

    # Dedication
    dedication = agent["dedication"] or 0

    # Legacy
    if best_placement == 1:
        placement_score = 100
    elif best_placement and best_placement <= 10:
        placement_score = 80
    elif best_placement and best_placement <= 25:
        placement_score = 60
    elif best_placement and best_placement <= 50:
        placement_score = 40
    elif best_placement and best_placement <= 100:
        placement_score = 20
    else:
        placement_score = 0

    if best_year_tags >= 12:
        tag_score = 80
    elif best_year_tags >= 9:
        tag_score = 60
    elif best_year_tags >= 6:
        tag_score = 40
    elif best_year_tags >= 3:
        tag_score = 20
    else:
        tag_score = 0

    legacy = min(100, placement_score + tag_score)

    # Consistency
    average_tags = total_tags / years_played if years_played else 0

    if average_tags >= 10:
        consistency = 100
    elif average_tags >= 8:
        consistency = 80
    elif average_tags >= 6:
        consistency = 60
    elif average_tags >= 4:
        consistency = 40
    elif average_tags >= 2:
        consistency = 20
    else:
        consistency = 0

    return {
        "offense": offense,
        "vigilance": vigilance,
        "dedication": dedication,
        "legacy": legacy,
        "consistency": consistency
    }

def get_placement_badges(db, agent_id):
    placements = db.execute("""
        SELECT placement
        FROM agent_years
        WHERE agent_id = %s
        AND (status = 'Played' OR status IS NULL)
        AND placement IS NOT NULL
    """, (agent_id,)).fetchall()

    earned_badges = []

    for year in placements:
        if year["placement"] == 1:
            if "So You're Him" not in earned_badges:
                earned_badges.append("So You're Him")

        if year["placement"] <= 10:
            if "True ConTENder" not in earned_badges:
                earned_badges.append("True ConTENder")

    return earned_badges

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

    db = get_db()

    agent = db.execute("""
        SELECT id
        FROM agents
        WHERE name = %s
    """, (session["name"],)).fetchone()

    new_badges = []

    if agent:
        earned_badges = get_placement_badges(db, agent["id"])

        for badge_name in earned_badges:
            db.execute("""
                INSERT INTO badges (agent_id, badge_name)
                VALUES (%s, %s)
                ON CONFLICT (agent_id, badge_name) DO NOTHING
            """, (agent["id"], badge_name))

            notification = db.execute("""
                SELECT notified
                FROM badges
                WHERE agent_id = %s AND badge_name = %s
            """, (agent["id"], badge_name)).fetchone()

            if not notification["notified"]:
                new_badges.append(badge_name)

                db.execute("""
                    UPDATE badges
                    SET notified = TRUE
                    WHERE agent_id = %s AND badge_name = %s
                """, (agent["id"], badge_name))

    db.commit()
    db.close()

    return render_template("home.html", new_badges=new_badges)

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

            status = request.form.get("status" + str(i), "Played")

            if status not in ["Played", "Opted Out", "Retired"]:
                status = "Played"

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
                (agent_id, year_id, placement, tagged_by, tagged_on, status)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (agent_id, year_id, placement or None, tagged_by or None, tagged_on or None, status))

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

    db = get_db()

    if request.method == "POST":
        agent_name = request.form["agent_name"]

        agent = db.execute("""
            SELECT name
            FROM agents
            WHERE name = %s
        """, (agent_name,)).fetchone()

        db.close()

        if not agent:
            return redirect(url_for("search_agent"))

        return redirect(url_for("edit_agent", agent_name=agent["name"]))

    agents = db.execute("""
        SELECT name
        FROM agents
        ORDER BY name
    """).fetchall()

    db.close()

    return render_template("search_agent.html", agents=agents)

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

                status = request.form.get("status" + str(i), "Played")

                if status not in ["Played", "Opted Out", "Retired"]:
                    status = "Played"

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
                    (agent_id, year_id, placement, tagged_by, tagged_on, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (agent_id, year_id, placement or None, tagged_by or None, tagged_on or None, status))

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
            agent_years.tagged_on,
            agent_years.status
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
                "people_tagged": people_tagged,
                "status": year_info["status"] or "Played"
            })

        else:
            years_data.append({
                "number": i + 1,
                "title": year_titles[i],
                "year": "",
                "placement": "",
                "tagged_by": "",
                "tagged_on": "",
                "people_tagged": "",
                "status": "Played"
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
            agent_years.tagged_on,
            agent_years.status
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
            "status": year["status"] or "Played",
            "survival_time": survival_time
        })

    placements = []

    for year in years_data:
        if year["placement"] is not None:
            placements.append(year["placement"])

    personal_best = min(placements) if placements else None

    scores = get_agent_scores(db, agent)

    db.close()

    return render_template(
        "agent_profile.html",
        agent=agent,
        years_data=years_data,
        personal_best=personal_best,
        offense=scores["offense"],
        vigilance=scores["vigilance"],
        dedication=scores["dedication"],
        legacy=scores["legacy"],
        consistency=scores["consistency"]
    )

@app.route("/badges/<int:agent_id>")
def badge_collection(agent_id):
    if not session.get("authenticated"):
        return redirect("/")

    db = get_db()

    agent = db.execute("""
        SELECT id, name
        FROM agents
        WHERE id = %s
    """, (agent_id,)).fetchone()

    if not agent:
        db.close()
        return "Agent not found", 404

    badges = db.execute("""
        SELECT badge_name, unlocked_on
        FROM badges
        WHERE agent_id = %s
        ORDER BY unlocked_on
    """, (agent_id,)).fetchall()

    viewer = db.execute("""
        SELECT id
        FROM agents
        WHERE name = %s
    """, (session["name"],)).fetchone()

    viewer_badges = []

    if viewer:
        viewer_badges = db.execute("""
            SELECT badge_name
            FROM badges
            WHERE agent_id = %s
        """, (viewer["id"],)).fetchall()

    viewer_badges_acquired = []

    for badge in viewer_badges:
        viewer_badges_acquired.append(badge["badge_name"])

    if viewer:
        viewer_badges_acquired.extend(
            get_placement_badges(db, viewer["id"])
        )

    all_badges = [
        {
            "name": "Honorable",
            "description": "Mission passed, Respect+.",
            "image": "honorable.png"
        },
        {
            "name": "Unemployed",
            "description": "Did you really do the thing?",
            "image": "unemployed.png"
        },
        {
            "name": "In This Town, Everybody Goes Out Tagging, Except Me!",
            "description": "HUSS HUSS HUSS... I'm sorry.",
            "image": "huss.png"
        },
        {
            "name": "So You're Him",
            "description": "The pinnacle of Sticker Tag. No one's done it twice. Will you be the first?",
            "image": "him.png"
        },
        {
            "name": "True ConTENder",
            "description": "So you know how to play. Let's.",
            "image": "contender.png"
        }
    ]

    badges_acquired = []

    for badge in badges:
        if badge["badge_name"] not in badges_acquired:
            badges_acquired.append(badge["badge_name"])

    placement_badges = get_placement_badges(db, agent_id)

    for badge_name in placement_badges:
        if badge_name not in badges_acquired:
            badges_acquired.append(badge_name)

    db.close()

    is_own_profile = agent["name"] == session["name"]

    if is_own_profile:
        displayed_badges = all_badges
    else:
        displayed_badges = []

        for badge in all_badges:
            if badge["name"] in badges_acquired:
                displayed_badges.append(badge)

    progress = round(len(badges_acquired) / len(all_badges) * 100)

    return render_template(
        "badges.html",
        agent=agent,
        badges=displayed_badges,
        badges_acquired=badges_acquired,
        total_badges=len(all_badges),
        viewer_badges_acquired=viewer_badges_acquired,
        progress=progress,
        is_own_profile=is_own_profile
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
    if not session.get("authenticated"):
            return redirect("/")
    
    return render_template("years.html")

@app.route("/years/<int:year>")
def year_breakdown(year):
    if not session.get("authenticated"):
        return redirect("/")
    
    if year not in game_end_dates or game_end_dates[year] is None:
        abort(404)

    start_date = datetime.strptime(
        game_start_dates[year], "%Y-%m-%d %H:%M"
    ).date()

    return redirect(url_for(
        "day_breakdown",
        year=year,
        day=start_date.isoformat()
    ))


@app.route("/years/<int:year>/<day>")
def day_breakdown(year, day):
    if not session.get("authenticated"):
        return redirect("/")
    
    if year not in game_end_dates or game_end_dates[year] is None:
        abort(404)

    start_date = datetime.strptime(
        game_start_dates[year], "%Y-%m-%d %H:%M"
    ).date()

    end_date = datetime.strptime(
        game_end_dates[year], "%Y-%m-%d"
    ).date()

    try:
        day_date = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError:
        abort(404)

    if day_date < start_date or day_date > end_date:
        abort(404)

    previous_day = None
    next_day = None

    if day_date > start_date:
        previous_day = (day_date - timedelta(days=1)).isoformat()

    if day_date < end_date:
        next_day = (day_date + timedelta(days=1)).isoformat()

    db = get_db()

    tags = db.execute("""
        SELECT TO_TIMESTAMP(agent_years.tagged_on, 'YYYY-MM-DD"T"HH24:MI') AS timestamp,
            agents.name AS target_name,
            agent_years.tagged_by AS tagger
        FROM agent_years
        JOIN years ON agent_years.year_id = years.id
        JOIN agents ON agent_years.agent_id = agents.id
        WHERE years.year = %s
        AND agent_years.tagged_on IS NOT NULL
        AND agent_years.tagged_on::timestamp::date = %s
        ORDER BY agent_years.tagged_on::timestamp
    """, (year, day_date)).fetchall()

    for tag in tags:
        message = random.choice(death_messages)
        tag["message"] = message.format(
            tagged=tag["target_name"],
            tagger=tag["tagger"]
        )

    db.close()

    formatted_date = day_date.strftime("%B %d, %Y").replace(" 0", " ")

    return render_template(
        "day_breakdown.html",
        year=year,
        tags=tags,
        formatted_date=formatted_date,
        previous_day=previous_day,
        next_day=next_day
    )

@app.route("/compare", methods=["GET", "POST"])
def compare():
    if not session.get("authenticated"):
        return redirect("/")

    db = get_db()

    agents = db.execute("""
        SELECT id, name
        FROM agents
        ORDER BY name
    """).fetchall()

    agent1 = None
    agent2 = None
    scores1 = None
    scores2 = None

    if request.method == "GET":
        agent1_id = request.args.get("agent1")

        if agent1_id:
            try:
                agent1_id = int(agent1_id)

                agent1 = db.execute("""
                    SELECT agents.id, agents.name, stats.dedication
                    FROM agents
                    LEFT JOIN stats ON agents.id = stats.agent_id
                    WHERE agents.id = %s
                """, (agent1_id,)).fetchone()

            except ValueError:
                agent1 = None

    if request.method == "POST":
        agent1_id = request.form["agent1"]
        agent2_id = request.form["agent2"]

        agent1 = db.execute("""
            SELECT agents.id, agents.name, stats.dedication
            FROM agents
            LEFT JOIN stats ON agents.id = stats.agent_id
            WHERE agents.id = %s
        """, (agent1_id,)).fetchone()

        agent2 = db.execute("""
            SELECT agents.id, agents.name, stats.dedication
            FROM agents
            LEFT JOIN stats ON agents.id = stats.agent_id
            WHERE agents.id = %s
        """, (agent2_id,)).fetchone()

        if agent1 and agent2:
            scores1 = get_agent_scores(db, agent1)
            scores2 = get_agent_scores(db, agent2)

    db.close()

    return render_template(
        "compare.html",
        agents=agents,
        agent1=agent1,
        agent2=agent2,
        scores1=scores1,
        scores2=scores2
    )

@app.route("/unlock-badge", methods=["POST"])
def unlock_badge():
    if not session.get("authenticated"):
        return jsonify({"message": "Not authenticated"}), 401

    badge_name = request.json.get("badge_name")

    allowed_badges = [
        "Honorable",
        "Unemployed",
        "In This Town, Everybody Goes Out Tagging, Except Me!"
    ]

    if badge_name not in allowed_badges:
        return jsonify({"message": "Invalid badge"}), 400

    db = get_db()

    agent = db.execute("""
        SELECT id
        FROM agents
        WHERE name = %s
    """, (session["name"],)).fetchone()

    if not agent:
        db.close()
        return jsonify({"message": "Agent profile not found"}), 404

    result = db.execute("""
        INSERT INTO badges (agent_id, badge_name)
        VALUES (%s, %s)
        ON CONFLICT (agent_id, badge_name) DO NOTHING
        RETURNING badge_name
    """, (agent["id"], badge_name)).fetchone()

    db.commit()
    db.close()

    if result:
        return jsonify({"message": "Badge unlocked!"})

    return jsonify({"message": "You already have this badge!"})

@app.route("/about")
def about():
    if not session.get("authenticated"):
            return redirect("/")
    
    return render_template("about.html")

if __name__ == "__main__":
    app.run(port=3000, debug=True)
