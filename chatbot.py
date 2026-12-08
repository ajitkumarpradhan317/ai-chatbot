"""FAQ matching: Transformer embeddings, with an NLTK keyword fallback."""
import json
import re
from pathlib import Path

from nltk.stem import PorterStemmer
from nltk.tokenize import wordpunct_tokenize

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
STOP = set("a an the is are am do does i you your my me we to of on in for can how what when will it and or".split())
FOLLOWUP = re.compile(r"\b(more|else|what about|and then|that|it|details)\b", re.I)
GREETING = re.compile(r"^\s*(hi|hello|hey)\b[\s!.]*$", re.I)
FALLBACK = "Sorry, I don't know that yet. Try asking about shipping, returns, payments or passwords."


class Chatbot:
    def __init__(self, faq_path=Path(__file__).parent / "data/faqs.json", use_model=True):
        self.faqs = json.loads(Path(faq_path).read_text(encoding="utf-8"))
        self.by_id = {f["id"]: f for f in self.faqs}
        self.pairs = [(q, f["id"]) for f in self.faqs for q in f["questions"]]
        self.stemmer = PorterStemmer()
        self.model = None
        if use_model:
            try:
                from transformers import AutoModel, AutoTokenizer
                self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
                self.model = AutoModel.from_pretrained(MODEL).eval()
                self.vectors = self._embed([q for q, _ in self.pairs])
            except Exception as error:
                self.model = None
                print(f"Transformer unavailable, using keyword matching: {error}")

    def _embed(self, texts):
        import torch
        batch = self.tokenizer(texts, padding=True, truncation=True, return_tensors="pt")
        with torch.no_grad():
            output = self.model(**batch).last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1)
        mean = (output * mask).sum(1) / mask.sum(1)
        return torch.nn.functional.normalize(mean, dim=1)

    def _stems(self, text):
        return {self.stemmer.stem(w) for w in wordpunct_tokenize(text.lower())
                if w.isalnum() and w not in STOP}

    def _match(self, message):
        if self.model is not None:
            scores = (self.vectors @ self._embed([message])[0]).tolist()
            threshold = 0.5
        else:
            words = self._stems(message)
            scores = []
            for question, _ in self.pairs:
                other = self._stems(question)
                scores.append(len(words & other) / max(len(words | other), 1))
            threshold = 0.2
        best = max(range(len(scores)), key=scores.__getitem__)
        intent = self.pairs[best][1] if scores[best] >= threshold else None
        return intent, round(float(scores[best]), 3)

    def reply(self, message, last_intent=None):
        """Return (answer, intent, score). last_intent gives conversation context."""
        if GREETING.match(message):
            return "Hello! How can I help you?", last_intent, 1.0
        intent, score = self._match(message)
        if intent:
            return self.by_id[intent]["answer"], intent, score
        if last_intent in self.by_id and FOLLOWUP.search(message):
            return self.by_id[last_intent]["followup"], last_intent, score
        return FALLBACK, None, score
