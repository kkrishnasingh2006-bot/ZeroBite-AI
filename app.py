from prediction import predict_demand, food_data, food_units
from flask import Flask, render_template, request, redirect, url_for
from database import get_db_connection, init_db
from datetime import date
import math

app = Flask(__name__)

# Initialize SQLite Database
init_db()


# ================= HOME PAGE =================

@app.route("/")
def home():
    return render_template("main.html")


# ================= DASHBOARD =================

@app.route("/dashboard")
def dashboard():

    conn = get_db_connection()

    total_items = conn.execute("""
        SELECT COUNT(*) FROM inventory
    """).fetchone()[0]

    fresh_items = conn.execute("""
        SELECT COUNT(*) FROM inventory
        WHERE expiry_date > date('now', 'localtime', '+3 days')
    """).fetchone()[0]

    expiring_items = conn.execute("""
        SELECT COUNT(*) FROM inventory
        WHERE expiry_date BETWEEN date('now', 'localtime')
        AND date('now', 'localtime', '+3 days')
    """).fetchone()[0]

    expired_items = conn.execute("""
        SELECT COUNT(*) FROM inventory
        WHERE expiry_date < date('now', 'localtime')
    """).fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total_items=total_items,
        fresh_items=fresh_items,
        expiring_items=expiring_items,
        expired_items=expired_items
    )


# ================= INVENTORY PAGE =================

@app.route("/inventory")
def inventory():

    conn = get_db_connection()

    foods = conn.execute("""
        SELECT *,
        CASE
            WHEN expiry_date < date('now', 'localtime')
                THEN 'Expired'

            WHEN expiry_date <= date('now', 'localtime', '+3 days')
                THEN 'Expiring Soon'

            ELSE 'Fresh'
        END AS status

        FROM inventory
        ORDER BY expiry_date
    """).fetchall()

    conn.close()

    return render_template(
        "inventory.html",
        foods=foods
    )


# ================= ADD FOOD =================

@app.route("/add_food", methods=["POST"])
def add_food():

    name = request.form["name"].strip()
    category = request.form["category"]
    unit = request.form["unit"]
    expiry_date = request.form["expiry_date"]
    added_date = date.today().isoformat()

    try:
        quantity = float(request.form["quantity"])
        date.fromisoformat(expiry_date)

        if not name or not math.isfinite(quantity) or quantity <= 0:
            raise ValueError

    except ValueError:
        return "Invalid food details", 400

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO inventory
        (name, category, quantity, unit, added_date, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        name,
        category,
        quantity,
        unit,
        added_date,
        expiry_date
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("inventory"))


# ================= EDIT FOOD =================

@app.route("/edit_food/<int:id>", methods=["GET", "POST"])
def edit_food(id):

    conn = get_db_connection()

    food = conn.execute(
        "SELECT * FROM inventory WHERE id = ?",
        (id,)
    ).fetchone()

    if food is None:
        conn.close()
        return "Food item not found", 404

    if request.method == "POST":

        name = request.form["name"].strip()
        category = request.form["category"]
        unit = request.form["unit"]
        expiry_date = request.form["expiry_date"]

        try:
            quantity = float(request.form["quantity"])
            date.fromisoformat(expiry_date)

            if not name or not math.isfinite(quantity) or quantity <= 0:
                raise ValueError

        except ValueError:
            conn.close()
            return "Invalid food details", 400

        conn.execute("""
            UPDATE inventory
            SET name = ?,
                category = ?,
                quantity = ?,
                unit = ?,
                expiry_date = ?
            WHERE id = ?
        """, (
            name,
            category,
            quantity,
            unit,
            expiry_date,
            id
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("inventory"))

    conn.close()

    return render_template(
        "edit_food.html",
        food=food
    )


# ================= DELETE FOOD =================

@app.route("/delete_food/<int:id>", methods=["POST"])
def delete_food(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM inventory WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("inventory"))


# ================= RUN APPLICATION =================

# ================= EXPIRY ALERTS =================

@app.route("/alerts")
def alerts():

    conn = get_db_connection()

    records = conn.execute("""
        SELECT * FROM inventory
        WHERE expiry_date <= date('now', 'localtime', '+3 days')
        ORDER BY expiry_date
    """).fetchall()

    conn.close()

    foods = []
    today = date.today()

    for record in records:

        food = dict(record)

        expiry = date.fromisoformat(food["expiry_date"])

        days_left = (expiry - today).days

        if days_left < 0:
            food["message"] = "Expired"
            food["alert_class"] = "alert-expired"

        elif days_left == 0:
            food["message"] = "Expires Today!"
            food["alert_class"] = "alert-today"

        elif days_left == 1:
            food["message"] = "Expires Tomorrow"
            food["alert_class"] = "alert-soon"

        else:
            food["message"] = f"Expires in {days_left} days"
            food["alert_class"] = "alert-soon"

        foods.append(food)

    return render_template("alerts.html", foods=foods)


# ================= AI DEMAND PREDICTION =================

@app.route("/prediction", methods=["GET", "POST"])
def prediction():

    results = []
    history = []
    food_name = ""
    unit = ""
    days = 1
    error = ""

    if request.method == "POST":

        food_name = request.form.get("food_name", "")

        try:
            days = int(request.form.get("days", 1))

            if food_name not in food_data or not 1 <= days <= 7:
                raise ValueError

            results = predict_demand(food_name, days)
            history = food_data[food_name]
            unit = food_units[food_name]

        except ValueError:
            error = "Please select a valid food and duration."

    return render_template(
        "prediction.html",
        food_names=list(food_data.keys()),
        food_name=food_name,
        results=results,
        history=history,
        unit=unit,
        days=days,
        error=error
    )

# ================= WASTE ANALYTICS =================

@app.route("/analytics")
def analytics():

    conn = get_db_connection()

    stats = conn.execute("""
        SELECT
            COUNT(*) AS total,
            COUNT(CASE WHEN expiry_date >
                date('now', 'localtime', '+3 days')
                THEN 1 END) AS fresh,
            COUNT(CASE WHEN expiry_date BETWEEN
                date('now', 'localtime') AND
                date('now', 'localtime', '+3 days')
                THEN 1 END) AS expiring,
            COUNT(CASE WHEN expiry_date <
                date('now', 'localtime')
                THEN 1 END) AS expired
        FROM inventory
    """).fetchone()

    categories = conn.execute("""
        SELECT category, COUNT(*) AS total
        FROM inventory
        GROUP BY category
        ORDER BY category
    """).fetchall()

    conn.close()

    total = stats["total"]
    fresh = stats["fresh"]
    expiring = stats["expiring"]
    expired = stats["expired"]

    expiry_rate = round(
        (expired / total) * 100, 2
    ) if total > 0 else 0

    category_names = [
        row["category"] for row in categories
    ]

    category_counts = [
        row["total"] for row in categories
    ]

    return render_template(
        "analytics.html",
        total=total,
        fresh=fresh,
        expiring=expiring,
        expired=expired,
        expiry_rate=expiry_rate,
        category_names=category_names,
        category_counts=category_counts
    )

# ================= SMART RECOMMENDATIONS =================

@app.route("/recommendations")
def recommendations():

    conn = get_db_connection()

    foods = conn.execute("""
        SELECT * FROM inventory
        ORDER BY expiry_date
    """).fetchall()

    conn.close()

    suggestions = []
    today = date.today()

    expired = 0
    expiring = 0
    fresh = 0

    for food in foods:

        expiry = date.fromisoformat(food["expiry_date"])
        days_left = (expiry - today).days

        if days_left < 0:

            expired += 1

            suggestions.append({
                "icon": "⚠️",
                "title": "Expiry Date Passed",
                "message": f"{food['name']} has passed its recorded expiry date. Review and remove unsuitable stock.",
                "type": "danger"
            })

        elif days_left <= 3:

            expiring += 1

            suggestions.append({
                "icon": "⏳",
                "title": "Priority Inventory",
                "message": f"{food['name']} expires in {days_left} day(s). Review its condition and storage requirements.",
                "type": "warning"
            })

        else:

            fresh += 1

    if len(foods) == 0:

        suggestions.append({
            "icon": "📦",
            "title": "Start Managing Inventory",
            "message": "Add food items to receive personalized recommendations.",
            "type": "info"
        })

    elif expired == 0 and expiring == 0:

        suggestions.append({
            "icon": "✅",
            "title": "No Upcoming Expiry Alerts",
            "message": "No recorded items are expired or expiring within three days.",
            "type": "success"
        })

    if expired > 0:

        suggestions.append({
            "icon": "📊",
            "title": "Improve Purchase Planning",
            "message": "Review purchasing patterns and avoid ordering more food than required.",
            "type": "info"
        })

    suggestions.append({
        "icon": "🤖",
        "title": "AI Demand Forecasting",
        "message": "Compare estimated demand with available stock before purchasing additional food.",
        "type": "info"
    })

    suggestions.append({
        "icon": "🌱",
        "title": "Follow FEFO Method",
        "message": "First Expired, First Out: prioritize suitable stock with the earliest upcoming expiry date.",
        "type": "success"
    })

    suggestions.append({
        "icon": "🌍",
        "title": "Sustainable Food Management",
        "message": "Maintain proper food storage and record discarded food to understand waste patterns.",
        "type": "success"
    })

    return render_template(
        "recommendations.html",
        suggestions=suggestions,
        total=len(foods),
        expired=expired,
        expiring=expiring,
        fresh=fresh
    )

# ================= SUSTAINABILITY TRACKER =================

@app.route("/sustainability", methods=["GET", "POST"])
def sustainability():

    error = ""

    if request.method == "POST":

        food_name = request.form.get(
            "food_name", ""
        ).strip()

        action = request.form.get("action", "")

        try:

            quantity = float(
                request.form.get("quantity", "")
            )

            if (
                not food_name
                or not math.isfinite(quantity)
                or quantity <= 0
                or action not in ["Saved", "Wasted"]
            ):
                raise ValueError

            conn = get_db_connection()

            conn.execute("""
                INSERT INTO sustainability
                (food_name, quantity, action, recorded_date)
                VALUES (?, ?, ?, ?)
            """, (
                food_name,
                quantity,
                action,
                date.today().isoformat()
            ))

            conn.commit()
            conn.close()

            return redirect(url_for("sustainability"))

        except ValueError:

            error = "Please enter valid food details."

    conn = get_db_connection()

    records = conn.execute("""
        SELECT * FROM sustainability
        ORDER BY id DESC
    """).fetchall()

    saved = conn.execute("""
        SELECT COALESCE(SUM(quantity), 0)
        FROM sustainability
        WHERE action = 'Saved'
    """).fetchone()[0]

    wasted = conn.execute("""
        SELECT COALESCE(SUM(quantity), 0)
        FROM sustainability
        WHERE action = 'Wasted'
    """).fetchone()[0]

    conn.close()

    total = saved + wasted

    recovery_rate = round(
        (saved / total) * 100, 2
    ) if total > 0 else 0

    return render_template(
        "sustainability.html",
        records=records,
        saved=round(saved, 2),
        wasted=round(wasted, 2),
        recovery_rate=recovery_rate,
        total_actions=len(records),
        error=error
    )

if __name__ == "__main__":
    app.run(port=5000, debug=False)
