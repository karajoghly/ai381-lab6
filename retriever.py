import os
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

MIN_SCORE = float(os.getenv("MIN_SCORE", "0.2"))

chunks = []
for name in ["kb/en.md", "kb/ar.md"]:
    text = Path(name).read_text(encoding="utf-8")
    for part in text.split("## ")[1:]:
        chunks.append(part.strip().replace("\n", ": "))

vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
matrix = vectorizer.fit_transform(chunks)


def search(question, k=2):
    scores = (matrix @ vectorizer.transform([question]).T).toarray().ravel()
    best = scores.argsort()[::-1][:k]
    return [chunks[i] for i in best if scores[i] >= MIN_SCORE]


if __name__ == "__main__":
    for q in ["How long is the router warranty?", "كم خصم الطلاب؟", "Who won the world cup?"]:
        print(q, "->", search(q))