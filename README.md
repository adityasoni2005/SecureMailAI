# 🛡️ SecureMailAI — Email Intelligence Platform

AI-powered email classification with **Explainable AI (SHAP)**, **prompt injection detection**, and **LLaMA-powered analysis**.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Flask](https://img.shields.io/badge/Flask-3.1-green)
![Docker](https://img.shields.io/badge/Docker-Ready-blue)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Spam/Ham Classification** | TF-IDF + ComplementNB with 99%+ accuracy |
| **Explainable AI** | SHAP-based word-level contribution analysis |
| **Human Explanations** | Plain-English summaries of classification decisions |
| **Credential Detection** | Detects OTPs, passwords, CVVs, account numbers |
| **Prompt Injection Guard** | TF-IDF + Logistic Regression blocks injection attacks |
| **LLaMA AI Chat** | Ask questions about emails via Ollama/LLaMA |
| **Dashboard** | Real-time stats, classification history |

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────┐
│                    Frontend (SPA)                     │
│   HTML + CSS (Glassmorphism) + Vanilla JavaScript    │
├──────────┬──────────────┬────────────────────────────┤
│ Classify │   AI Chat    │        Dashboard           │
└──────┬───┴──────┬───────┴──────────┬─────────────────┘
       │          │                  │
       ▼          ▼                  ▼
┌──────────────────────────────────────────────────────┐
│                Flask API (Python)                     │
│  /api/classify  /api/chat  /api/prompt-check         │
├──────────┬──────────────┬────────────────────────────┤
│ Classifier│ Prompt Guard │    LLaMA Integration      │
│ NB + TFIDF│ LR + TFIDF   │    Ollama REST API        │
└──────────┴──────────────┴────────────────────────────┘
```

## 🚀 Quick Start

### Option 1: Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.app.txt

# 2. Copy environment config
cp .env.example .env

# 3. Start the server
python src/app.py

# 4. Open in browser
# → http://localhost:5000
```

### Option 2: Docker

```bash
# 1. Copy environment config
cp .env.example .env

# 2. Build and run (includes Ollama for LLaMA)
docker compose up --build

# 3. Pull a LLaMA model (first time only)
docker exec securemailai-ollama ollama pull llama3.2

# 4. Open in browser
# → http://localhost:5000
```

### Option 3: Production (Gunicorn / Waitress)

```bash
# Linux/Mac — Gunicorn
cd src && gunicorn -w 2 -b 0.0.0.0:5000 --timeout 120 wsgi:app

# Windows — Waitress
cd src && waitress-serve --host=0.0.0.0 --port=5000 wsgi:app
```

## 📁 Project Structure

```
BARCLAYS_PROJECT/
├── src/
│   ├── app.py                 # Flask application
│   ├── classifier.py          # Spam/Ham classifier + SHAP
│   ├── prompt_guard.py        # Prompt injection detector
│   ├── llama_integration.py   # Ollama/LLaMA connection
│   ├── config.py              # Environment configuration
│   ├── wsgi.py                # Production WSGI entry point
│   ├── templates/
│   │   └── index.html         # Main SPA template
│   └── static/
│       ├── css/styles.css     # Design system
│       └── js/app.js          # Frontend logic
├── models/
│   ├── spam_classifier_model.pkl
│   └── tfidf_vectorizer.pkl
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_model_training.ipynb
│   └── 03_prompt_injection_model.ipynb
├── Dockerfile
├── docker-compose.yml
├── requirements.app.txt
├── .env.example
└── README.md
```

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main web interface |
| `/api/classify` | POST | Classify email → `{email_text: "..."}` |
| `/api/prompt-check` | POST | Check for injection → `{text: "..."}` |
| `/api/chat` | POST | AI chat → `{prompt: "...", email_context: "..."}` |
| `/api/health` | GET | System health check |

## ⚙️ Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_HOST` | `0.0.0.0` | Server bind address |
| `FLASK_PORT` | `5000` | Server port |
| `FLASK_DEBUG` | `true` | Debug mode (set `false` in production) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `llama3.2` | LLaMA model to use |

## 📝 License

This project is for educational and demonstration purposes.
