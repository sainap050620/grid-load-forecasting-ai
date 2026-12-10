# ⚡ German Power Grid Load Forecasting API
![CI Pipeline](https://github.com/sainap050620/grid-load-forecasting-ai/actions/workflows/ci.yml/badge.svg)

**Live demo:** [https://grid-load-forecasting-ai.onrender.com/docs](https://grid-load-forecasting-ai.onrender.com/docs) (interactive API docs). It runs on a free instance, so the first request after idle can take up to a minute.


A containerised microservice that forecasts electricity grid demand (MW) from temperature and calendar features, the kind of short-term load estimate transmission system operators use for reserve balancing.

> The model is trained on **real data**: hourly German grid load (ENTSO-E), temperature (Open-Meteo) and public holidays, 2015–2020. The focus of this project is the **production setup** around the model: validation, testing, CI and containerisation.

## 🏗️ Architecture

```
POST /predict ──► Pydantic schema validation ──► RandomForest model ──► predicted_load_mw
GET  /health  ──► service + model status
```

| Component | File | Role |
|---|---|---|
| Data | `data/fetch_data.py`, `data/de_load_hourly.csv` | Real hourly German load + temperature + holidays (see below) |
| Model training | `src/model.py` | Trains a `RandomForestRegressor` on the real data, reports holdout metrics, saves `model.joblib` |
| API | `src/app.py` | FastAPI app; loads (or trains) the model at startup |
| Input contract | `src/schemas.py` | Pydantic v2 models with strict value ranges |
| Tests | `tests/test_api.py` | Health check, successful prediction, rejection of invalid input |
| CI | `.github/workflows/ci.yml` | Trains the model and runs the tests on every push and PR |

## 📊 Data & Model Performance

Trained on **real data**, not synthetic: 50,400 hourly observations, Jan 2015 – Sep 2020.

| Signal | Source | License |
|---|---|---|
| Actual total load, Germany (MW) | [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/) via [Open Power System Data](https://data.open-power-system-data.org/time_series/) | CC BY 4.0 |
| Temperature (°C) | [Open-Meteo](https://open-meteo.com/) historical archive (ERA5), population-weighted over 6 large cities | CC BY 4.0 |
| Public holidays | Nationwide German holidays via the [`holidays`](https://pypi.org/project/holidays/) package | MIT |

Evaluated on a chronological holdout (Oct 2019 – Sep 2020, never seen in training; it includes the COVID-19 lockdown demand dip):

| Model | MAE (MW) | MAPE |
|---|---|---|
| Baseline: mean load per hour and weekday/weekend | 4,708 | n/a |
| Random forest (this API) | 3,194 | 6.2% |

The model only sees weather and calendar features (no lagged load), so it suits scenario estimation rather than short-term dispatch. Refresh the data with `pip install holidays requests && python data/fetch_data.py`.

## 🔒 Input Validation

Requests outside realistic ranges are rejected with HTTP `422` before they reach the model:

| Field | Type | Allowed range |
|---|---|---|
| `temperature_celsius` | float | −30 to 50 |
| `hour_of_day` | int | 0 to 23 |
| `day_of_week` | int | 0 (Mon) to 6 (Sun) |
| `is_holiday` | int | 0 or 1 |

## 📚 Dataset

| | |
|---|---|
| **Load** | *Actual total load, Germany*, ENTSO-E Transparency Platform, via the [Open Power System Data](https://data.open-power-system-data.org/time_series/) "Time series" package (hourly, 2015-01 to 2020-09). License: CC BY 4.0 |
| **Temperature** | [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) historical weather API (ERA5 reanalysis), population-weighted mean of Berlin, Hamburg, Munich, Cologne, Frankfurt and Stuttgart. License: CC BY 4.0 |
| **Holidays** | Nationwide German public holidays from the [`holidays`](https://pypi.org/project/holidays/) Python package |
| **In this repo** | `data/de_load_hourly.csv` (50,400 rows), built by `data/fetch_data.py` |

Please credit ENTSO-E, Open Power System Data and Open-Meteo if you reuse the data.

## 🚀 Quickstart

### Local

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python -m src.model               # train and save the model
python -m pytest tests/           # run the test suite
uvicorn src.app:app --reload      # start the API on http://localhost:8000
```

### Docker

```bash
docker build -t grid-load-api .
docker run -p 8000:8000 grid-load-api
```

The model is trained during the image build, so the container starts ready to serve.

## 📡 Example Request

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"temperature_celsius": 14.0, "hour_of_day": 12, "day_of_week": 2, "is_holiday": 0}'
```

```json
{"predicted_load_mw": 67867.46, "model_version": "random-forest-v2-real-data"}
```

Interactive API docs are available at `http://localhost:8000/docs`, or on the live service at https://grid-load-forecasting-ai.onrender.com/docs.

## 🛠️ Tech Stack

Python 3.11 · FastAPI · Pydantic v2 · scikit-learn · Pytest · Docker · GitHub Actions
