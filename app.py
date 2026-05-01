from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import math
from datetime import datetime, timedelta
import random

app = Flask(__name__)
CORS(app)

# ─────────────────────────────────────────
#  INITIAL ZONE DATA (replace via CSV upload)
# ─────────────────────────────────────────
zones = [
    {"id":1,"name":"Saravanampatti","lat":11.087,"lng":76.996,"cases":142,"population":58000},
    {"id":2,"name":"Ganapathy",     "lat":11.046,"lng":76.981,"cases":98, "population":72000},
    {"id":3,"name":"Peelamedu",     "lat":11.017,"lng":77.013,"cases":76, "population":65000},
    {"id":4,"name":"Singanallur",   "lat":10.998,"lng":77.031,"cases":54, "population":51000},
    {"id":5,"name":"Vadavalli",     "lat":11.038,"lng":76.937,"cases":37, "population":43000},
    {"id":6,"name":"Kuniyamuthur",  "lat":10.965,"lng":76.972,"cases":29, "population":38000},
    {"id":7,"name":"Sulur",         "lat":11.025,"lng":77.123,"cases":22, "population":35000},
    {"id":8,"name":"Thondamuthur",  "lat":11.032,"lng":76.873,"cases":18, "population":29000},
]

# Simulated historical case counts (7 days) for each zone
history = {z["id"]: [max(1, z["cases"] + random.randint(-15, 5) * i // 4)
                     for i in range(7, 0, -1)] + [z["cases"]]
           for z in zones}

# ─────────────────────────────────────────
#  RISK CALCULATION
# ─────────────────────────────────────────
def calculate_risk(zone):
    """
    Risk score 0–100 based on:
      • Case density (cases per 1000 population)   → 50%
      • Growth rate over last 3 days               → 30%
      • Population vulnerability factor            → 20%
    """
    case_density = (zone["cases"] / zone["population"]) * 1000
    density_score = min(100, case_density * 14)

    hist = history.get(zone["id"], [zone["cases"]])
    if len(hist) >= 3:
        growth = ((hist[-1] - hist[-3]) / max(1, hist[-3])) * 100
    else:
        growth = 0
    growth_score = min(100, max(0, growth * 2))

    pop_factor = min(100, (zone["population"] / 80000) * 100)

    risk = (density_score * 0.50) + (growth_score * 0.30) + (pop_factor * 0.20)
    return round(min(100, max(1, risk)), 1)

def risk_label(score):
    if score >= 75: return "Critical"
    if score >= 55: return "High"
    if score >= 35: return "Moderate"
    return "Low"

# ─────────────────────────────────────────
#  SEIR MODEL
# ─────────────────────────────────────────
def calculate_seir(zone_list):
    total_pop = sum(z["population"] for z in zone_list)
    I = sum(z["cases"] for z in zone_list)
    R = int(I * 0.62)
    E = int(I * 0.28)
    S = max(0, total_pop - I - R - E)

    # Transmission rate β derived from average growth
    avg_growth = 0
    for z in zone_list:
        hist = history.get(z["id"], [z["cases"]])
        if len(hist) >= 2:
            avg_growth += (hist[-1] - hist[-2]) / max(1, hist[-2])
    avg_growth = avg_growth / max(1, len(zone_list))
    beta = round(max(0.05, min(0.9, 0.3 + avg_growth)), 3)

    Rt = round(beta * (S / total_pop) * (total_pop / max(1, I + 1)), 2)

    return {
        "S": S, "E": E, "I": I, "R": R,
        "beta": beta, "Rt": Rt,
        "total_population": total_pop,
        "status": "Epidemic growing" if Rt > 1.0 else "Sub-epidemic threshold"
    }

# ─────────────────────────────────────────
#  FORECAST (simple growth projection)
# ─────────────────────────────────────────
def forecast_cases(zone_list, days=3):
    total = sum(z["cases"] for z in zone_list)
    growth_rate = 1.11   # 11% daily growth (calibrated from SEIR)
    projection = []
    base = total
    base_date = datetime.now()
    for i in range(1, days + 1):
        base = round(base * growth_rate)
        projection.append({
            "day": i,
            "date": (base_date + timedelta(days=i)).strftime("%d %b"),
            "cases": base
        })
    return {"current": total, "forecast": projection, "growth_rate": growth_rate}

# ─────────────────────────────────────────
#  LIVE SIMULATION TICK (optional, called by frontend)
# ─────────────────────────────────────────
def simulate_tick():
    for z in zones:
        delta = random.randint(-3, 5)
        z["cases"] = max(1, z["cases"] + delta)
        hist = history.get(z["id"], [])
        hist.append(z["cases"])
        if len(hist) > 14:
            hist.pop(0)
        history[z["id"]] = hist

# ─────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────

@app.route("/")
def index():
    return jsonify({"status": "FluTwin API running", "version": "2.0"})

@app.route("/api/data", methods=["GET"])
def get_data():
    """Return all zones with risk scores and labels."""
    result = []
    for z in zones:
        risk = calculate_risk(z)
        result.append({**z, "risk": risk, "risk_label": risk_label(risk)})
    return jsonify(result)

@app.route("/api/seir", methods=["GET"])
def seir():
    """Return SEIR model values."""
    return jsonify(calculate_seir(zones))

@app.route("/api/forecast", methods=["GET"])
def forecast():
    """Return 3-day case forecast."""
    return jsonify(forecast_cases(zones))

@app.route("/api/history", methods=["GET"])
def get_history():
    """Return 8-day trend data (for chart)."""
    total_by_day = []
    max_days = max(len(v) for v in history.values()) if history else 8
    for day_idx in range(max_days):
        day_total = 0
        for z in zones:
            hist = history.get(z["id"], [])
            if day_idx < len(hist):
                day_total += hist[day_idx]
        label_date = datetime.now() - timedelta(days=(max_days - 1 - day_idx))
        total_by_day.append({
            "date": label_date.strftime("%d %b"),
            "cases": day_total
        })
    return jsonify(total_by_day)

@app.route("/api/tick", methods=["POST"])
def tick():
    """Advance one simulation step (called by frontend timer)."""
    simulate_tick()
    return jsonify({"status": "ticked"})

@app.route("/api/add", methods=["POST"])
def add_zone():
    """Add a new zone via JSON body."""
    data = request.json
    required = ["name", "lat", "lng", "cases", "population"]
    missing = [k for k in required if k not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400
    new_id = max((z["id"] for z in zones), default=0) + 1
    zone = {
        "id": new_id,
        "name": str(data["name"]),
        "lat": float(data["lat"]),
        "lng": float(data["lng"]),
        "cases": int(data["cases"]),
        "population": int(data["population"])
    }
    zones.append(zone)
    history[new_id] = [zone["cases"]]
    return jsonify({"message": "Zone added successfully", "zone": zone}), 201

@app.route("/api/delete/<int:zone_id>", methods=["DELETE"])
def delete_zone(zone_id):
    """Delete a zone by ID."""
    global zones
    before = len(zones)
    zones = [z for z in zones if z["id"] != zone_id]
    if len(zones) < before:
        history.pop(zone_id, None)
        return jsonify({"message": f"Zone {zone_id} deleted"})
    return jsonify({"error": "Zone not found"}), 404

@app.route("/api/upload", methods=["POST"])
def upload_csv():
    """Upload a CSV file to replace zone data."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files["file"]
    try:
        df = pd.read_csv(file)
        required_cols = {"name", "lat", "lng", "cases", "population"}
        missing_cols = required_cols - set(df.columns.str.lower())
        if missing_cols:
            return jsonify({"error": f"Missing CSV columns: {list(missing_cols)}"}), 400
        df.columns = df.columns.str.lower()
        global zones
        zones = []
        history.clear()
        for i, row in df.iterrows():
            z = {
                "id": i + 1,
                "name": str(row["name"]).strip(),
                "lat": float(row["lat"]),
                "lng": float(row["lng"]),
                "cases": int(row["cases"]),
                "population": int(row["population"])
            }
            zones.append(z)
            history[z["id"]] = [z["cases"]]
        return jsonify({"message": f"CSV loaded: {len(zones)} zones imported"})
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500

@app.route("/api/alerts", methods=["GET"])
def get_alerts():
    """Return auto-generated alerts for high-risk zones."""
    alerts = []
    for z in zones:
        risk = calculate_risk(z)
        seir = calculate_seir([z])
        if risk >= 75:
            alerts.append({
                "zone": z["name"], "risk": risk, "level": "Critical",
                "message": f"Outbreak threshold exceeded — {z['cases']} cases, Rt {seir['Rt']}",
                "color": "#ff4b6e"
            })
        elif risk >= 55:
            alerts.append({
                "zone": z["name"], "risk": risk, "level": "High",
                "message": f"Elevated case density — {z['cases']} cases, risk {risk}",
                "color": "#ffb830"
            })
    alerts.sort(key=lambda a: a["risk"], reverse=True)
    return jsonify(alerts)

# ─────────────────────────────────────────
if __name__ == "__main__":
    print("\n✅  FluTwin API starting on http://127.0.0.1:5000")
    print("📋  Available endpoints:")
    print("    GET  /api/data      — All zones with risk scores")
    print("    GET  /api/seir      — SEIR model output")
    print("    GET  /api/forecast  — 3-day forecast")
    print("    GET  /api/history   — 8-day trend data")
    print("    GET  /api/alerts    — Active risk alerts")
    print("    POST /api/tick      — Advance simulation")
    print("    POST /api/add       — Add a zone (JSON)")
    print("    POST /api/upload    — Upload CSV")
    print("    DELETE /api/delete/<id>  — Remove a zone\n")
    app.run(debug=True, port=5000)
