"""
SecureMailAI — Flask Application
Main entry point for the Email Classifier web application.
"""
import sys
import os

# Ensure src/ is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS

from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG
from classifier import EmailClassifier
from prompt_guard import PromptGuard
from llama_integration import generate_response

# ── Initialise Flask ──────────────────────────────────────────────────
app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), "templates"),
    static_folder=os.path.join(os.path.dirname(__file__), "static"),
)
CORS(app)

# ── Load models at startup ───────────────────────────────────────────
print("\n🔧 Loading models …")
email_classifier = EmailClassifier()
print("✅ Email classifier ready")
prompt_guard = PromptGuard()
print("✅ Prompt guard ready")
print("🚀 SecureMailAI is ready!\n")


# ── Routes ────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main SPA."""
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
def health():
    """Health check endpoint."""
    from llama_integration import _ollama_available

    return jsonify(
        {
            "status": "ok",
            "models": {
                "email_classifier": email_classifier.model is not None,
                "prompt_guard": prompt_guard.model is not None,
                "llama_available": _ollama_available(),
            },
        }
    )


@app.route("/api/classify", methods=["POST"])
def classify_email():
    """
    Classify an email as spam / ham.
    Body: { "email_text": "..." }
    """
    data = request.get_json(force=True)
    email_text = data.get("email_text", "").strip()

    if not email_text:
        return jsonify({"error": "email_text is required"}), 400

    result = email_classifier.classify(email_text)
    return jsonify(result)


@app.route("/api/prompt-check", methods=["POST"])
def prompt_check():
    """
    Check user text for prompt-injection attempts.
    Body: { "text": "..." }
    """
    data = request.get_json(force=True)
    text = data.get("text", "").strip()

    if not text:
        return jsonify({"error": "text is required"}), 400

    result = prompt_guard.check(text)
    return jsonify(result)


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Chat with LLaMA about an email.
    Body: { "prompt": "...", "email_context": "...", "classification": {...} }
    The prompt is first checked for injection.
    """
    data = request.get_json(force=True)
    user_prompt = data.get("prompt", "").strip()
    email_context = data.get("email_context", "").strip() or None
    classification = data.get("classification", None)

    if not user_prompt:
        return jsonify({"error": "prompt is required"}), 400

    # Guard against prompt injection
    guard_result = prompt_guard.check(user_prompt)
    if guard_result["label"] == "Injection Detected":
        return jsonify(
            {
                "response": (
                    "⚠️ Your input was flagged as a potential prompt-injection "
                    "attempt and has been blocked for security."
                ),
                "source": "guard",
                "guard_result": guard_result,
            }
        )

    # Generate LLaMA response
    llama_result = generate_response(user_prompt, email_context, classification)
    llama_result["guard_result"] = guard_result
    return jsonify(llama_result)


# ── Error Handlers ────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error"}), 500


# ── Run ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
