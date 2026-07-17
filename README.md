# AI-Powered Cough Monitoring System

An end-to-end, AI-powered health monitoring application that detects cough events from audio input, monitors real-time environmental metrics (AQI, Temperature, Humidity), and analyzes correlations between environmental irritants and respiratory health.

---

## 🚀 System Architecture

```mermaid
graph TD
    A[Next.js React Frontend] <-->|HTTP / REST API| B[FastAPI Backend]
    B <-->|Read/Write| C[SQLite Database]
    B <-->|Inference| D[PyTorch SimpleCoughCNN Model]
    B -->|Async Fetch| E[WAQI Air Quality API]
    B -->|Async Fetch| F[OpenWeatherMap API]
```

### 1. Frontend (Next.js)
- **Framework**: Next.js (Pages router) with React.
- **Data Visualization**: Interactive time-series and scatter plots powered by `recharts`.
- **Aesthetic**: Premium Light UI (`bg: #F8FAFC`, `surface: #FFFFFF`) with micro-animations.
- **Client Hydration Guard**: Standardized client-rendering hooks (`ClientTime`, `ClientDate`) to ensure timezone and locale compatibility between SSR and local browsers.

### 2. Backend (FastAPI)
- **Framework**: FastAPI (asynchronous REST API).
- **ORM**: SQLAlchemy + SQLite (`cough_monitor.db`).
- **External API Fetching**: Concurrently queries Air Quality (WAQI) and Weather (OpenWeatherMap) parameters dynamically cached for 5-minute durations.
- **Endpoints**:
  - `/api/v1/predict/upload`: Single audio file diagnostic.
  - `/api/v1/predict/start-session` / `/api/v1/predict/end-session/{id}`: Real-time monitoring session logging.
  - `/api/v1/environment/current`: Active weather/air readings.
  - `/api/v1/dashboard/summary`: High-level aggregated statistics.
  - `/api/v1/history/sessions`: Past session logs.

### 3. Machine Learning (PyTorch)
- **Architecture**: `SimpleCoughCNN` (convolutional network processing Mel-spectrogram audio representation).
- **Metrics**: **0.932 ROC-AUC**, **92.2% Accuracy**, and **0.640 F1-Score** at the optimal threshold of `0.90`.
- **Inference**: Dynamically loads `best_model.pth` and runs prediction on CPU. Handles fallback mock-prediction if the model is absent.

---

## 🛠️ Environment Configuration (`.env`)

Create/update the `.env` file in the root directory. This contains configurations for both database connections and external environmental API integrations:

```ini
# --- API Keys ---
# 1. WAQI Token: Register at https://aqicn.org/api/ to get a token. Used for AQI and PM2.5/PM10 levels.
WAQI_API_TOKEN=your_waqi_token_here

# 2. OpenWeatherMap API Key: Register at https://openweathermap.org/api. Used for Temperature and Humidity.
OPENWEATHER_API_KEY=your_openweather_key_here

# (Optional/Deprecated) IQAir Token
IQAIR_API_KEY=your_iqair_key_here

# --- Database Config ---
# Connection string for SQLAlchemy
DATABASE_URL=sqlite:///./cough_monitor.db

# --- App Settings ---
APP_NAME=Cough Monitor
APP_VERSION=1.0.0
DEBUG=True
UPLOAD_DIR=uploads
MAX_FILE_SIZE_MB=100

# --- Geolocation / AQI Target City ---
# Default station/city settings for environmental telemetry
DEFAULT_CITY=Kanpur
DEFAULT_LAT=26.4499
DEFAULT_LON=80.3319
```

---

## 🏃 Running the Application

### 1. Prerequisites
Ensure Python 3.10+ and Node.js 18+ are installed.

### 2. Startup Backend
Start the FastAPI server from the root directory:

```bash
# Activate Virtual Environment (Windows)
.\venv\Scripts\activate

# Start Uvicorn Server on Port 8000
python -m uvicorn backend.main:app --port 8000 --reload
```
*API docs will be available at: http://localhost:8000/docs*

### 3. Startup Frontend
Start the Next.js development server from the `frontend` directory:

```bash
# Navigate to frontend
cd frontend

# Run dev server
npm run dev
```
*Web dashboard will be available at: http://localhost:3000*

### 4. Model Training & Re-evaluation
If you wish to re-train the model, run:
```bash
python clean_retrain.py
```
This updates `saved_models/audio/best_model.pth` using `SimpleCoughCNN` trained on the preprocessed audio segments.

---

## 📁 Project Directory Structure

```text
├── backend/                   # FastAPI Server Files
│   ├── api/routes/            # API endpoints (predict, environment, history, dashboard)
│   ├── services/              # Core logic layer (audio processing, environment client, analytics)
│   ├── config.py              # Environment configuration loader
│   ├── database.py            # SQLite schema initialization
│   └── main.py                # Server entrypoint
├── frontend/                  # Next.js Web Application
│   ├── pages/
│   │   └── index.js           # Core react dashboard
│   ├── package.json           # Frontend dependencies
│   └── next.config.js         # Next.js settings
├── ml/                        # Machine Learning Pipeline
│   ├── audio/
│   │   ├── dataset.py         # PyTorch Mel-Spectrogram dataset loader
│   │   ├── model.py           # Model architectures
│   │   ├── simple_model.py    # SimpleCoughCNN class definition
│   │   ├── train.py           # Training execution script
│   │   └── predict.py         # Wrapper for model inference
│   └── preprocessing/         # Audio cleaning & processing modules
├── datasets/                  # Audio datasets & splits (CSV metadata maps)
├── saved_models/              # Trained models (.pth files)
├── clean_retrain.py           # Direct pipeline training script
└── .env                       # Environment configuration secrets
```
