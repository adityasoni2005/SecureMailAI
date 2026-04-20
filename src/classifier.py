"""
Email Classifier — TF-IDF + Naive Bayes with SHAP explainability.
Classifies emails as Spam or Ham, detects credentials, and provides
word-level SHAP explanations.
"""
import pickle
import re
import numpy as np
from config import SPAM_MODEL_PATH, TFIDF_VECTORIZER_PATH


class EmailClassifier:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self._load_models()

    def _load_models(self):
        """Load the trained model and TF-IDF vectorizer from disk."""
        with open(SPAM_MODEL_PATH, "rb") as f:
            self.model = pickle.load(f)
        with open(TFIDF_VECTORIZER_PATH, "rb") as f:
            self.vectorizer = pickle.load(f)

    # ── Credential Detection ──────────────────────────────────────────
    _CRED_PATTERNS = {
        "OTP / Auth Code": r"\b\d{4,8}\b.*(?:otp|code|verify|auth)",
        "Password": r"(?:password|passwd|pwd)\s*[:=]?\s*\S+",
        "CVV": r"\b(?:cvv|cvc|security\s*code)\b",
        "Card Number": r"\b(?:\d[ -]*?){13,19}\b",
        "Account Number": r"(?:account|acct)\s*(?:no|number|#)?\s*[:=]?\s*\d+",
        "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    }

    def detect_credentials(self, text: str) -> list[dict]:
        """Return a list of credential risk matches found in the text."""
        text_lower = text.lower()
        results = []
        for label, pattern in self._CRED_PATTERNS.items():
            if re.search(pattern, text_lower):
                results.append({"type": label, "pattern": pattern})
        return results

    # ── Word-level contribution (model-based) ─────────────────────────
    def _get_word_contributions(self, vec):
        """
        Compute per-word contribution to the classification using
        the Naive Bayes log-probability differences.
        This is faster and more robust than SHAP for NB models.
        """
        feature_names = self.vectorizer.get_feature_names_out()

        # For ComplementNB / MultinomialNB, feature_log_prob_ gives
        # the log-prob of each feature per class.
        # Shape: (n_classes, n_features)
        log_probs = self.model.feature_log_prob_

        # Difference: positive → contributes to spam (class 1),
        #             negative → contributes to ham (class 0)
        if log_probs.shape[0] == 2:
            # log P(word|spam) - log P(word|ham)
            diff = log_probs[1] - log_probs[0]
        else:
            diff = log_probs[0]

        # Weight by the actual TF-IDF values in this email
        vec_arr = vec.toarray().flatten()
        contributions = diff * vec_arr

        # Get the indices of non-zero features
        nonzero = np.nonzero(vec_arr)[0]
        if len(nonzero) == 0:
            return []

        # Sort by absolute contribution
        sorted_idx = nonzero[np.argsort(np.abs(contributions[nonzero]))[::-1]]
        top_indices = sorted_idx[:8]

        explanation = []
        for i in top_indices:
            word = feature_names[i]
            contrib = float(contributions[i])
            if abs(contrib) < 1e-6:
                continue
            explanation.append(
                {
                    "word": word,
                    "contribution": round(contrib, 4),
                    "direction": "Spam" if contrib > 0 else "Ham",
                }
            )
        return explanation

    # ── Human-readable explanation ────────────────────────────────────
    def _generate_human_explanation(
        self, label: str, confidence: float,
        explanation: list[dict], cred_risks: list[dict],
    ) -> str:
        """Build a plain-English paragraph explaining the classification."""
        conf_pct = f"{confidence * 100:.1f}%"

        # Separate spam/ham contributing words
        spam_words = [e["word"] for e in explanation if e["direction"] == "Spam"]
        ham_words  = [e["word"] for e in explanation if e["direction"] == "Ham"]

        def quote_list(words, limit=4):
            words = words[:limit]
            if not words:
                return None
            if len(words) == 1:
                return f'"{words[0]}"'
            return ", ".join(f'"{w}"' for w in words[:-1]) + f' and "{words[-1]}"'

        parts = []

        if label == "Spam":
            parts.append(
                f"This email has been classified as **Spam** with "
                f"**{conf_pct} confidence**."
            )
            if spam_words:
                parts.append(
                    f"The model flagged it because it contains words and phrases "
                    f"strongly associated with spam emails, such as "
                    f"{quote_list(spam_words)}."
                )
            if ham_words:
                parts.append(
                    f"Some words like {quote_list(ham_words)} lean toward "
                    f"legitimate email, but they were not sufficient to override "
                    f"the spam signals."
                )
        else:
            parts.append(
                f"This email has been classified as **Ham (Safe)** with "
                f"**{conf_pct} confidence**."
            )
            if ham_words:
                parts.append(
                    f"The content contains language typical of legitimate emails, "
                    f"including words like {quote_list(ham_words)}."
                )
            if spam_words:
                parts.append(
                    f"A few words such as {quote_list(spam_words)} have minor "
                    f"spam-like characteristics, but they are outweighed by the "
                    f"overall legitimate tone."
                )

        if cred_risks:
            risk_names = [r["type"] for r in cred_risks]
            parts.append(
                f"⚠️ **Credential Risk:** This email appears to contain "
                f"sensitive information ({', '.join(risk_names)}). "
                f"Exercise caution before sharing or forwarding."
            )

        if not spam_words and not ham_words:
            parts.append(
                "The model did not find strong distinguishing features in this email."
            )

        return " ".join(parts)

    # ── Classification ────────────────────────────────────────────────
    def classify(self, email_text: str) -> dict:
        """
        Classify an email and return:
        - label (Spam / Ham)
        - confidence (0–1)
        - explanation (top contributing words)
        - human_explanation (plain-English summary)
        - credential_risks (detected sensitive data)
        """
        vec = self.vectorizer.transform([email_text])

        # Prediction
        pred = self.model.predict(vec)[0]
        proba = self.model.predict_proba(vec)[0]
        label = "Spam" if pred == 1 else "Ham"
        confidence = float(proba[1]) if pred == 1 else float(proba[0])

        # Word-level explanation
        explanation = self._get_word_contributions(vec)

        # Credential detection
        cred_risks = self.detect_credentials(email_text)

        # Human-readable summary
        human_explanation = self._generate_human_explanation(
            label, confidence, explanation, cred_risks
        )

        return {
            "label": label,
            "confidence": round(confidence, 4),
            "spam_probability": round(float(proba[1]), 4),
            "ham_probability": round(float(proba[0]), 4),
            "explanation": explanation,
            "human_explanation": human_explanation,
            "credential_risks": cred_risks,
        }
