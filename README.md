# FluTwin — Influenza Digital Twin System
### Full-Stack | Flask Backend + HTML Frontend

---

## PROJECT STRUCTURE

```
flutwin/
├── app.py              ← Flask backend (API server)
├── index.html          ← Frontend (open in browser)
├── requirements.txt    ← Python dependencies
├── sample_data.csv     ← Sample hospital data for testing
└── README.md
```

---

## STEP 1 — INSTALL DEPENDENCIES

Open terminal inside the `flutwin/` folder:

```bash
pip install -r requirements.txt
```

---

## STEP 2 — START THE BACKEND SERVER

```bash
python app.py
```

You should see:
```
✅  FluTwin API running on http://127.0.0.1:5000
```

---

## STEP 3 — OPEN THE FRONTEND

Double-click `index.html` OR open in browser:
- Chrome / Edge / Firefox all work
- The top-right indicator turns GREEN when connected to backend

---

## STEP 4 — LOAD YOUR DATA

**Option A — Upload CSV via browser:**
1. Go to Data Management tab
2. Click "Upload CSV → Flask server"
3. Select your CSV file

**Option B — Direct API call:**
```bash
curl -X POST http://127.0.0.1:5000/api/upload \
     -F "file=@your_data.csv"
```

**CSV format required:**
```
name,lat,lng,cases,population
Saravanampatti,11.087,76.996,142,58000
Ganapathy,11.046,76.981,98,72000
```

---

## API ENDPOINTS

| Method | Endpoint          | Description              |
|--------|-------------------|--------------------------|
| GET    | /api/data         | All zones + risk scores  |
| GET    | /api/seir         | SEIR model output        |
| GET    | /api/forecast     | 3-day forecast           |
| GET    | /api/history      | 8-day trend data         |
| GET    | /api/alerts       | Active risk alerts       |
| POST   | /api/add          | Add zone (JSON body)     |
| POST   | /api/upload       | Upload CSV file          |
| POST   | /api/tick         | Advance one simulation   |
| DELETE | /api/delete/<id>  | Remove a zone            |

---

## OFFLINE MODE

If the Flask server is not running, the frontend automatically switches to
**local simulation mode** — all features still work with simulated data.

---

## RISK CALCULATION

Risk score (0–100) = weighted combination of:
- Case density per 1,000 population → 50%
- Growth rate over last 3 days       → 30%
- Population vulnerability factor    → 20%

| Score | Level    | Action                          |
|-------|----------|---------------------------------|
| ≥ 75  | Critical | Immediate containment required  |
| 55–74 | High     | Enhanced surveillance           |
| 35–54 | Moderate | Monitor closely                 |
| < 35  | Low      | Standard surveillance           |

---

## TECH STACK

- **Backend:** Python 3.x, Flask, Flask-CORS, Pandas
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js
- **Models:** SIR/SEIR hybrid epidemiological model
- **Map:** Canvas-based geospatial rendering (WGS84)
- **Heatmap:** Gaussian kernel density with custom colormaps
