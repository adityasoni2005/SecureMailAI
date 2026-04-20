"""
Prompt Injection Guard — TF-IDF + Logistic Regression with SHAP.
Detects prompt-injection attempts in user inputs before they reach LLaMA.
"""
import numpy as np
import pandas as pd
import shap
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from config import PROMPT_INJECTION_DATASET


class PromptGuard:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.explainer = None
        self._train_model()

    def _train_model(self):
        """Train the prompt-injection detector from the dataset."""
        print("[PromptGuard] Loading dataset …")
        df = pd.read_csv(PROMPT_INJECTION_DATASET)
        df = df.drop_duplicates(subset=["text"]).reset_index(drop=True)

        X = df["text"]
        y = df["label"]

        X_train, _, y_train, _ = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        self.vectorizer = TfidfVectorizer(
            max_features=3000, ngram_range=(1, 2), stop_words="english"
        )
        X_train_vec = self.vectorizer.fit_transform(X_train)

        self.model = LogisticRegression(class_weight="balanced", max_iter=1000)
        self.model.fit(X_train_vec, y_train)

        # SHAP explainer
        self.explainer = shap.Explainer(self.model, X_train_vec)
        print("[PromptGuard] Model ready ✓")

    def check(self, text: str) -> dict:
        """
        Check whether the input contains a prompt-injection attempt.
        Returns label, confidence, and SHAP explanation.
        """
        vec = self.vectorizer.transform([text])

        pred = self.model.predict(vec)[0]
        proba = self.model.predict_proba(vec)[0]
        label = "Injection Detected" if pred == 1 else "Safe"
        confidence = float(proba[1]) if pred == 1 else float(proba[0])

        # SHAP
        shap_values = self.explainer(vec)
        feature_names = self.vectorizer.get_feature_names_out()
        vals = shap_values.values[0]

        top_indices = np.argsort(np.abs(vals))[-5:][::-1]

        explanation = []
        for i in top_indices:
            word = feature_names[i]
            contrib = float(vals[i])
            if abs(contrib) < 1e-6:
                continue
            explanation.append(
                {
                    "word": word,
                    "contribution": round(contrib, 4),
                    "direction": "Injection" if contrib > 0 else "Safe",
                }
            )

        return {
            "label": label,
            "confidence": round(confidence, 4),
            "injection_probability": round(float(proba[1]), 4),
            "explanation": explanation,
        }
