from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import date, datetime

app = Flask(__name__)
app.secret_key = "change-this-secret"  # needed for flash messages
DB_FILE = "emi_tracker.db"


# ---------- DB Utilities ----------
def connect_db():
    return sqlite3.connect(DB_FILE)


def init_db():
    conn = connect_db()
    c = conn.cursor()
    c.execute(CREATE TABLE IF NOT EXISTS emi (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card TEXT NOT NULL,
                    purchase TEXT NOT NULL,
                    amount REAL NOT NULL,
                    emi_months INT NOT NULL,
                    emi_per_month REAL NOT NULL,
                    due_date TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ("Pending","Paid"))
                )')
    conn.commit()
    conn.close()


def add_months(d: date, months: int) -> date:
    # Safe month addition without external libs
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    day = min(d.day, (date(year + month // 12, (month % 12) + 1, 1) - timedelta(days=1)).day) if False else d.day
    # Simpler: clamp day for months that have fewer days
    # Calculate last day of target month
    if month == 12:
        last_day = 31
    else:
        next_month_first = date(year if month < 12 else year + 1, month + 1 if month < 12 else 1, 1)
        last_day = (next_month_first - timedelta(days=1)).day
    day = min(d.day, last_day)
    return date(year, month, day)


from datetime import timedelta


def create_emi_schedule(card, purchase, amount, months, start_date):
    conn = connect_db()
    c = conn.cursor()
    emi_per_month = round(float(amount) / int(months), 2)
    # Insert one row per month with computed due_date
    start = datetime.fromisoformat(start_date).date()
    for m in range(months):
        # Use month-wise increment, due on same day as start_date (clamped to month-end)
        # Implement add_months properly
        base = start
        year = base.year + (base.month - 1 + m) // 12
        month = (base.month - 1 + m) % 12 + 1
        # last day of target month
        if month == 12:
            next_month_first = date(year + 1, 1, 1)
        else:
            next_month_first = date(year, month + 1, 1)
        last_day = (next_month_first - timedelta(days=1)).day
        day = min(base.day, last_day)
        due = date(year, month, day)

        c.execute(
            """INSERT INTO emi (card, purchase, amount, emi_months, emi_per_month, due_date, status)
               VALUES (?,?,?,?,?,?,?)""",
            (card, purchase, amount, months, emi_per_month, due.isoformat(), "Pending"),
        )
    conn.commit()
    conn.close()


def fetch_all():
    conn = connect_db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM emi ORDER BY date(due_date) ASC, id ASC")
    rows = cur.fetchall()
    conn.close()
    return rows


def mark_paid(emi_id):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("UPDATE emi SET status='Paid' WHERE id=?", (emi_id,))
    conn.commit()
    conn.close()


# ---------- Routes ----------
@app.route("/")
def index():
    init_db()
    rows = fetch_all()
    # Totals
    today = date.today()
    month_due = sum(r["emi_per_month"] for r in rows if r["status"] == "Pending" and datetime.fromisoformat(r["due_date"]).month == today.month and datetime.fromisoformat(r["due_date"]).year == today.year)
    total_outstanding = sum(r["emi_per_month"] for r in rows if r["status"] == "Pending")

    # Overall status counts
    paid_count = sum(1 for r in rows if r["status"] == "Paid")
    pending_count = sum(1 for r in rows if r["status"] == "Pending")

    # Per-card aggregations for outstanding (existing)
    per_card_pending = {}
    for r in rows:
        if r["status"] == "Pending":
            per_card_pending[r["card"]] = per_card_pending.get(r["card"], 0) + float(r["emi_per_month"])

    # ---------- NEW: Per-card utilization (Total, Paid, Pending, Util %) ----------
    # Note: total per card = sum of emi_per_month over all rows for that card (equals total purchase amounts)
    per_card_totals = {}
    per_card_paid = {}
    per_card_pend = {}

    for r in rows:
        card = r["card"]
        per_card_totals[card] = per_card_totals.get(card, 0.0) + float(r["emi_per_month"])
        if r["status"] == "Paid":
            per_card_paid[card] = per_card_paid.get(card, 0.0) + float(r["emi_per_month"])
        else:
            per_card_pend[card] = per_card_pend.get(card, 0.0) + float(r["emi_per_month"])

    # Build a stable ordered list of cards
    card_labels = sorted(set(list(per_card_totals.keys()) + list(per_card_pending.keys())))
    util_table = []
    for card in card_labels:
        total = round(per_card_totals.get(card, 0.0), 2)
        paid_amt = round(per_card_paid.get(card, 0.0), 2)
        pending_amt = round(per_card_pend.get(card, 0.0), 2)
        util = round((pending_amt / total * 100.0), 2) if total > 0 else 0.0
        util_table.append({
            "card": card,
            "total": total,
            "paid": paid_amt,
            "pending": pending_amt,
            "util_pct": util
        })

    # Data for charts
    chart_data = {
        "status_labels": ["Paid", "Pending"],
        "status_values": [paid_count, pending_count],
        "card_labels": card_labels,
        "card_values": [round(per_card_pending.get(c, 0.0), 2) for c in card_labels],
        # NEW: stacked chart data
        "card_paid_values": [round(per_card_paid.get(c, 0.0), 2) for c in card_labels],
        "card_pending_values": [round(per_card_pend.get(c, 0.0), 2) for c in card_labels],
        # for table (we'll also send util_table directly)
    }

    return render_template(
        "index.html",
        rows=rows,
        month_due=round(month_due, 2),
        total_outstanding=round(total_outstanding, 2),
        chart_data=json.dumps(chart_data),
        util_table=util_table
    )
@app.route("/add", methods=["GET", "POST"])
def add():
    init_db()
    if request.method == "POST":
        card = request.form["card"].strip()
        purchase = request.form["purchase"].strip()
        amount = float(request.form["amount"])
        months = int(request.form["months"])
        start_date = request.form["start_date"]
        if months <= 0 or amount <= 0:
            flash("Amount and months must be positive.", "danger")
            return redirect(url_for("add"))
        create_emi_schedule(card, purchase, amount, months, start_date)
        flash("EMI schedule created successfully.", "success")
        return redirect(url_for("index"))
    return render_template("add.html")


@app.route("/manage", methods=["GET", "POST"])
def manage():
    init_db()
    rows = fetch_all()
    if request.method == "POST":
        emi_id = int(request.form["emi_id"])
        mark_paid(emi_id)
        flash(f"EMI #{emi_id} marked as Paid.", "success")
        return redirect(url_for("manage"))
    return render_template("manage.html", rows=rows)


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
