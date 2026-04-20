"""
LLaMA Integration via Ollama REST API.
Sends prompts to a local Ollama instance and streams the response.
Falls back to a rule-based reply if Ollama is unavailable.
"""
import requests

from config import OLLAMA_BASE_URL, OLLAMA_MODEL


def _ollama_available() -> bool:
    """Check whether the Ollama daemon is reachable."""
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


def generate_response(
    user_prompt: str,
    email_context: str | None = None,
    classification_result: dict | None = None,
) -> dict:
    """
    Generate an AI response about an email.

    Parameters
    ----------
    user_prompt : str
        The user's question or instruction.
    email_context : str, optional
        The email body to analyse.
    classification_result : dict, optional
        Pre-computed classification result (label, confidence, explanation).

    Returns
    -------
    dict with keys: response, source ("llama" | "fallback"), model
    """
    # Build a system prompt
    system_msg = (
        "You are SecureMailAI, an expert email security analyst. "
        "Analyse the given email and answer the user's question concisely. "
        "If classification results are provided, reference them in your answer."
    )

    prompt_parts = [f"User question: {user_prompt}"]
    if email_context:
        prompt_parts.append(f"\n--- Email ---\n{email_context}\n--- End Email ---")
    if classification_result:
        prompt_parts.append(f"\nClassification result: {classification_result}")

    full_prompt = "\n".join(prompt_parts)

    if not _ollama_available():
        return _fallback_response(classification_result)

    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": full_prompt,
                "system": system_msg,
                "stream": False,
                "options": {"temperature": 0.5, "num_predict": 512},
            },
            timeout=60,
        )
        data = resp.json()
        return {
            "response": data.get("response", "No response generated."),
            "source": "llama",
            "model": OLLAMA_MODEL,
        }
    except Exception as e:
        return {
            "response": f"LLaMA error: {str(e)}. Using fallback analysis.",
            "source": "fallback",
            "model": "rule-based",
        }


def _fallback_response(classification_result: dict | None) -> dict:
    """Simple rule-based fallback when LLaMA is unavailable."""
    if classification_result:
        label = classification_result.get("label", "Unknown")
        conf = classification_result.get("confidence", 0)
        creds = classification_result.get("credential_risks", [])

        lines = [
            f"**Classification:** {label} (confidence {conf:.1%})",
        ]
        if creds:
            lines.append(
                "**⚠️ Credential risks detected:** "
                + ", ".join(c["type"] for c in creds)
            )
        top_words = classification_result.get("explanation", [])[:3]
        if top_words:
            lines.append("**Key signals:** " + ", ".join(
                f'"{w["word"]}" ({w["direction"]})' for w in top_words
            ))

        lines.append(
            "\n_LLaMA is currently offline. "
            "This is an automated summary based on the ML model output._"
        )
        return {
            "response": "\n".join(lines),
            "source": "fallback",
            "model": "rule-based",
        }

    return {
        "response": (
            "LLaMA is currently unavailable and no classification context was "
            "provided. Please try again later or classify an email first."
        ),
        "source": "fallback",
        "model": "rule-based",
    }
