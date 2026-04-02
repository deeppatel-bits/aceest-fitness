from flask import Flask, request, jsonify
import sqlite3
import random
from datetime import date

app = Flask(__name__)
DB_NAME = "aceest_fitness.db"

PROGRAM_TEMPLATES = {
    "Fat Loss": ["Full Body HIIT", "Circuit Training", "Cardio + Weights"],
    "Muscle Gain": ["Push/Pull/Legs", "Upper/Lower Split", "Full Body Strength"],
    "Beginner": ["Full Body 3x/week", "Light Strength + Mobility"]
}

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            age INTEGER,
            height REAL,
            weight REAL,
            program TEXT,
            calories INTEGER,
            target_weight REAL,
            target_adherence INTEGER,
            membership_status TEXT DEFAULT 'Active',
            membership_end TEXT
        );
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            date TEXT,
            workout_type TEXT,
            duration_min INTEGER,
            notes TEXT
        );
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT,
            week TEXT,
            adherence INTEGER
        );
    """)
    conn.commit()
    conn.close()

@app.route("/")
def index():
    return jsonify({"message": "ACEest Fitness API is running", "status": "ok"})

@app.route("/health")
def health():
    return jsonify({"status": "healthy"}), 200

@app.route("/clients", methods=["GET"])
def get_clients():
    conn = get_db()
    clients = conn.execute("SELECT * FROM clients ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(c) for c in clients])

@app.route("/clients", methods=["POST"])
def add_client():
    data = request.get_json()
    if not data or not data.get("name"):
        return jsonify({"error": "name is required"}), 400
    conn = get_db()
    try:
        conn.execute(
            """INSERT INTO clients (name, age, height, weight, program, calories,
               target_weight, target_adherence, membership_status, membership_end)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (data["name"], data.get("age"), data.get("height"), data.get("weight"),
             data.get("program"), data.get("calories"), data.get("target_weight"),
             data.get("target_adherence"), data.get("membership_status", "Active"),
             data.get("membership_end")),
        )
        conn.commit()
        return jsonify({"message": "Client {} added".format(data["name"])}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Client already exists"}), 409
    finally:
        conn.close()

@app.route("/clients/<name>", methods=["GET"])
def get_client(name):
    conn = get_db()
    client = conn.execute("SELECT * FROM clients WHERE name=?", (name,)).fetchone()
    conn.close()
    if not client:
        return jsonify({"error": "Client not found"}), 404
    return jsonify(dict(client))

@app.route("/clients/<name>", methods=["PUT"])
def update_client(name):
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    conn = get_db()
    client = conn.execute("SELECT * FROM clients WHERE name=?", (name,)).fetchone()
    if not client:
        conn.close()
        return jsonify({"error": "Client not found"}), 404
    fields = ["age", "height", "weight", "program", "calories",
              "target_weight", "target_adherence", "membership_status", "membership_end"]
    updates = {f: data[f] for f in fields if f in data}
    if updates:
        set_clause = ", ".join("{}=?".format(k) for k in updates)
        conn.execute("UPDATE clients SET {} WHERE name=?".format(set_clause),
                     list(updates.values()) + [name])
        conn.commit()
    conn.close()
    return jsonify({"message": "Client {} updated".format(name)})

@app.route("/clients/<name>", methods=["DELETE"])
def delete_client(name):
    conn = get_db()
    result = conn.execute("DELETE FROM clients WHERE name=?", (name,))
    conn.commit()
    conn.close()
    if result.rowcount == 0:
        return jsonify({"error": "Client not found"}), 404
    return jsonify({"message": "Client {} deleted".format(name)})

@app.route("/clients/<name>/generate-program", methods=["POST"])
def generate_program(name):
    conn = get_db()
    client = conn.execute("SELECT * FROM clients WHERE name=?", (name,)).fetchone()
    if not client:
        conn.close()
        return jsonify({"error": "Client not found"}), 404
    program_type = random.choice(list(PROGRAM_TEMPLATES.keys()))
    program_detail = random.choice(PROGRAM_TEMPLATES[program_type])
    conn.execute("UPDATE clients SET program=? WHERE name=?", (program_detail, name))
    conn.commit()
    conn.close()
    return jsonify({"client": name, "program": program_detail, "type": program_type})

@app.route("/clients/<name>/membership", methods=["GET"])
def check_membership(name):
    conn = get_db()
    client = conn.execute(
        "SELECT membership_status, membership_end FROM clients WHERE name=?", (name,)
    ).fetchone()
    conn.close()
    if not client:
        return jsonify({"error": "Client not found"}), 404
    return jsonify({"client": name, "status": client["membership_status"],
                    "renewal_date": client["membership_end"]})

@app.route("/clients/<name>/workouts", methods=["GET"])
def get_workouts(name):
    conn = get_db()
    workouts = conn.execute(
        "SELECT * FROM workouts WHERE client_name=? ORDER BY date DESC", (name,)
    ).fetchall()
    conn.close()
    return jsonify([dict(w) for w in workouts])

@app.route("/clients/<name>/workouts", methods=["POST"])
def add_workout(name):
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    conn = get_db()
    client = conn.execute("SELECT id FROM clients WHERE name=?", (name,)).fetchone()
    if not client:
        conn.close()
        return jsonify({"error": "Client not found"}), 404
    conn.execute(
        "INSERT INTO workouts (client_name, date, workout_type, duration_min, notes) VALUES (?,?,?,?,?)",
        (name, data.get("date", date.today().isoformat()),
         data.get("workout_type"), data.get("duration_min"), data.get("notes")),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Workout added"}), 201

@app.route("/clients/<name>/progress", methods=["GET"])
def get_progress(name):
    conn = get_db()
    rows = conn.execute(
        "SELECT week, adherence FROM progress WHERE client_name=? ORDER BY id", (name,)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/clients/<name>/progress", methods=["POST"])
def add_progress(name):
    data = request.get_json()
    if not data or "week" not in data or "adherence" not in data:
        return jsonify({"error": "week and adherence required"}), 400
    conn = get_db()
    conn.execute(
        "INSERT INTO progress (client_name, week, adherence) VALUES (?,?,?)",
        (name, data["week"], data["adherence"]),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Progress recorded"}), 201

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5001, debug=False)