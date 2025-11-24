from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate
import uvicorn

app = FastAPI(
    title="Dialect Classifier API",
    description="API for classifying Indian language dialects using TF-IDF and Logistic Regression",
    version="1.0.0"
)

# Add CORS middleware - ALLOW ALL ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods (GET, POST, etc.)
    allow_headers=["*"],  # Allow all headers
)

# Pydantic models for request/response
class PredictionRequest(BaseModel):
    text: str

class PredictionResponse(BaseModel):
    predicted_language: str
    probabilities: Dict[str, float]
    romanized_text: str

class TrainingData(BaseModel):
    data: Dict[str, List[str]]  # {language_name: [text_samples]}

class EvaluationResult(BaseModel):
    total_samples: int
    accuracy: float
    per_label_metrics: Dict[str, Dict[str, float]]
    confusion_matrix: Dict[str, Dict[str, int]]

# Global classifier instance
classifier = None


def romanize(snippet: str) -> str:
    """Romanize Devanagari text to ITRANS."""
    return transliterate(snippet, sanscript.DEVANAGARI, sanscript.ITRANS).lower()


class TfidfDialectClassifier:
    def __init__(self, ngram_range=(2, 5), model_type='logreg'):
        """
        model_type: 'logreg' or 'nb'
        ngram_range: tuple -> character n-gram range
        """
        self.ngram_range = ngram_range
        self.vectorizer = TfidfVectorizer(analyzer='char', ngram_range=ngram_range)
        if model_type == 'logreg':
            self.model = LogisticRegression(max_iter=1000)
        else:
            from sklearn.naive_bayes import MultinomialNB
            self.model = MultinomialNB()
        self.languages = []
        self.is_trained = False

    def fit(self, data: dict):
        """
        Train on a dict: {language_name: [list of text samples]}
        """
        texts, labels = [], []
        for lang, samples in data.items():
            for text in samples:
                roman_text = romanize(text)
                texts.append(roman_text)
                labels.append(lang)

        X = self.vectorizer.fit_transform(texts)
        self.model.fit(X, labels)
        self.languages = sorted(set(labels))
        self.is_trained = True

    def predict(self, text: str):
        """
        Return (predicted_language, probabilities_dict, romanized_text)
        """
        if not self.is_trained:
            raise ValueError("Model not trained yet")

        roman_text = romanize(text)
        X = self.vectorizer.transform([roman_text])
        probs = self.model.predict_proba(X)[0]
        pred = self.model.classes_[np.argmax(probs)]
        probs_dict = dict(zip(self.model.classes_, probs))
        return pred, probs_dict, roman_text


def load_corpus(file_path: str):
    """
    Load labeled text data from a file formatted as:
    text <tab> label
    """
    data = {}
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) != 2:
                continue
            text, label = parts
            data.setdefault(label, []).append(text)
    return data


# API Endpoints

@app.on_event("startup")
async def startup_event():
    """Load and train model on startup."""
    global classifier
    try:
        print("Loading training data...")
        data = load_corpus("./train.txt")

        print("Training classifier...")
        classifier = TfidfDialectClassifier(ngram_range=(2, 5), model_type='logreg')
        classifier.fit(data)

        print(f"Training complete! Loaded {len(classifier.languages)} languages: {classifier.languages}")
    except Exception as e:
        print(f"Warning: Could not load training data on startup: {e}")
        print("Model will need to be trained via /train endpoint")
        classifier = TfidfDialectClassifier(ngram_range=(2, 5), model_type='logreg')


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Dialect Classifier API",
        "status": "trained" if classifier and classifier.is_trained else "not trained",
        "languages": classifier.languages if classifier and classifier.is_trained else []
    }


@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    """Predict the dialect/language of input text."""
    if not classifier or not classifier.is_trained:
        raise HTTPException(status_code=400, detail="Model not trained yet. Please train first using /train endpoint.")

    try:
        pred, probs, roman_text = classifier.predict(request.text)
        return PredictionResponse(
            predicted_language=pred,
            probabilities=probs,
            romanized_text=roman_text
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")




@app.get("/languages")
async def get_languages():
    """Get list of supported languages."""
    if not classifier or not classifier.is_trained:
        raise HTTPException(status_code=400, detail="Model not trained yet")

    return {
        "languages": classifier.languages,
        "count": len(classifier.languages)
    }


@app.post("/evaluate")
async def evaluate(test_file_path: str = "test.txt"):
    """Evaluate the model on a test file."""
    if not classifier or not classifier.is_trained:
        raise HTTPException(status_code=400, detail="Model not trained yet")

    try:
        from collections import defaultdict

        true_labels = []
        pred_labels = []
        labels_set = set()

        with open(test_file_path, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("\t")
                if len(parts) != 2:
                    continue
                text, true_label = parts
                pred, _, _ = classifier.predict(text)
                true_labels.append(true_label)
                pred_labels.append(pred)
                labels_set.update([true_label, pred])

        labels = sorted(list(labels_set))

        tp = defaultdict(int)
        fp = defaultdict(int)
        fn = defaultdict(int)
        cm = {l: {l2: 0 for l2 in labels} for l in labels}

        for t, p in zip(true_labels, pred_labels):
            cm[t][p] += 1
            if t == p:
                tp[t] += 1
            else:
                fp[p] += 1
                fn[t] += 1

        total = len(true_labels)
        correct = sum(tp.values())
        accuracy = correct / total if total else 0

        per_label_metrics = {}
        for l in labels:
            prec = tp[l] / (tp[l] + fp[l]) if (tp[l] + fp[l]) > 0 else 0
            rec = tp[l] / (tp[l] + fn[l]) if (tp[l] + fn[l]) > 0 else 0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0
            per_label_metrics[l] = {
                "precision": prec,
                "recall": rec,
                "f1": f1
            }

        return EvaluationResult(
            total_samples=total,
            accuracy=accuracy,
            per_label_metrics=per_label_metrics,
            confusion_matrix=cm
        )

    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Test file not found: {test_file_path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evaluation error: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_trained": classifier is not None and classifier.is_trained
    }


if __name__ == "__main__":
    # Run the API
    uvicorn.run(app, host="0.0.0.0", port=8000)
