import json
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, session, jsonify

app = Flask(__name__)
app.secret_key = "ian-secret-change"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
STATE_FILE = DATA_DIR / "state.json"


def load_state():
    if not STATE_FILE.exists():
        data = {
            "balance": 0.0,
            "profit": 0.0,
            "pending": [],
            "profit_step": 1,
            "profit_multiplier": 1
        }
        STATE_FILE.write_text(json.dumps(data, indent=2))
        return data
    return json.loads(STATE_FILE.read_text())


def save_state(data):
    STATE_FILE.write_text(json.dumps(data, indent=2))


@app.route("/")
def main_page():
    data = load_state()
    submitted = request.args.get("submitted") == "1"
    return render_template(
        "main.html",
        balance=data["balance"],
        profit=data["profit"],
        pending=data["pending"],
        submitted=submitted
    )


@app.route("/invest", methods=["POST"])
def invest():
    amount = request.form.get("amount", "").strip()
    try:
        amount = float(amount)
    except ValueError:
        amount = 0.0

    if amount > 0:
        data = load_state()
        data["pending"].append({
            "id": len(data["pending"]) + 1,
            "amount": amount,
            "status": "pending"
        })
        save_state(data)

    return redirect(url_for("main_page", submitted=1))

# admin password (put near the top of file)
ADMIN_PASSWORD = "ian2025"   # change if you want

@app.route("/admin", methods=["GET", "POST"])
def admin():
    # if user is submitting the password
    if request.method == "POST" and "password" in request.form:
        if request.form["password"] == ADMIN_PASSWORD:
            session["admin"] = True
        else:
            return render_template("admin_login.html", error="Wrong password")

    # if not logged in, show login page
    if not session.get("admin"):
        return render_template("admin_login.html")

    # if logged in, show admin dashboard
    data = load_state()
    return render_template(
        "admin.html",
        balance=data["balance"],
        profit=data["profit"],
        pending=data["pending"],
        profit_step=data["profit_step"],
        profit_multiplier=data["profit_multiplier"]
    )

@app.route("/admin/approve/<int:item_id>", methods=["POST"])
def approve(item_id):
    if not session.get("admin"):
        return redirect(url_for("admin"))

    data = load_state()
    for item in data["pending"]:
        if item["id"] == item_id and item["status"] == "pending":
            data["balance"] += item["amount"]
            item["status"] = "approved"
            break
    save_state(data)
    return redirect(url_for("admin"))


@app.route("/admin/delete/<int:item_id>", methods=["POST"])
def delete(item_id):
    if not session.get("admin"):
        return redirect(url_for("admin"))

    data = load_state()
    data["pending"] = [p for p in data["pending"] if p["id"] != item_id]
    save_state(data)
    return redirect(url_for("admin"))

@app.route("/admin/profit_change", methods=["POST"])
def profit_change():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    direction = request.form.get("direction")
    data = load_state()
    step = data["profit_step"] * data["profit_multiplier"]
    if direction == "up":
        data["profit"] += step
    else:
        data["profit"] -= step
    save_state(data)
    return redirect(url_for("admin"))


@app.route("/admin/set_step", methods=["POST"])
def set_step():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    data = load_state()
    try:
        data["profit_step"] = float(request.form.get("profit_step", 1))
    except ValueError:
        pass
    save_state(data)
    return redirect(url_for("admin"))


@app.route("/admin/set_multiplier", methods=["POST"])
def set_multiplier():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    data = load_state()
    try:
      data["profit_multiplier"] = float(request.form.get("profit_multiplier", 1))
    except ValueError:
      pass
    save_state(data)
    return redirect(url_for("admin"))

@app.route("/api/state")
def api_state():
    data = load_state()
    return jsonify({
        "balance": data["balance"],
        "profit": data["profit"]
    })

@app.route("/admin/reset_balance", methods=["POST"])
def reset_balance():
    if not session.get("admin"):
        return redirect(url_for("admin"))

    data = load_state()
    data["balance"] = 0.0
    save_state(data)
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)