"""
Configuration for the Email Classifier application.
All settings are loaded from environment variables with sensible defaults.
"""
import os
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Model paths
SPAM_MODEL_PATH = os.path.join(BASE_DIR, "models", "spam_classifier_model.pkl")
TFIDF_VECTORIZER_PATH = os.path.join(BASE_DIR, "models", "tfidf_vectorizer.pkl")

# Prompt injection model settings
PROMPT_INJECTION_DATASET = os.path.join(BASE_DIR, "notebooks", "final_dataset.csv")

# LLaMA / Ollama settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Flask settings
FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "true").lower() in ("true", "1", "yes")
