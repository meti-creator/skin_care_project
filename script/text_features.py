"""Lab 2: inspect how a nearest-neighbor classifier uses review wording."""
import argparse
import math
import re
from collections import Counter

# Fictional labels refer only to greasiness, even if another feature is praised.
TRAINING = [
    ("smooth not greasy", "positive"),
    ("greasy not smooth", "negative"),
    ("it is greasy", "negative"),
    ("it is not greasy", "positive"),
    ("the finish feels oily", "negative"),
    ("the finish never feels oily", "positive"),
]


def tokenize(text):
    text = text.casefold().replace("’", "'")
    text = re.sub(r"\bit's\b", "it is", text)
    text = re.sub(r"\bisn't\b", "is not", text)
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text)


def features(text, pairs):
    words = tokenize(text)
    counts = Counter(words)
    if pairs:
        counts.update(f"{first} {second}" for first, second in zip(words, words[1:]))
    return counts


def fit(examples, pairs):
    """Learn word rarity from the training examples only."""
    documents = [features(text, pairs) for text, label in examples]
    frequency = Counter()
    for doc in documents:
        frequency.update(doc.keys())  # A word counts once per document.
    idf = {word: 1 + math.log((1 + len(documents)) / (1 + n))
           for word, n in frequency.items()}
    return idf, [vector(doc, idf) for doc in documents]


def vector(counts, idf):
    weights = {word: count * idf[word] for word, count in counts.items() if word in idf}
    length = math.sqrt(sum(w * w for w in weights.values()))
    return {word: weight / length for word, weight in weights.items()}


def classify(text, examples=TRAINING, pairs=True):
    idf, vectors = fit(examples, pairs)
    query = vector(features(text, pairs), idf)
    matches = []
    for (sentence, label), doc in zip(examples, vectors):
        # For unit-length vectors this dot product is cosine similarity.
        score = sum(weight * doc.get(word, 0) for word, weight in query.items())
        matches.append((score, sentence, label))
    matches.sort(key=lambda row: row[0], reverse=True)
    if not query:
        return "unclear", []
    winners = {label for score, _, label in matches if math.isclose(score, matches[0][0])}
    return (winners.pop() if len(winners) == 1 else "unclear"), matches


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", default="Smooth, not greasy.")
    text = parser.parse_args().text
    print("Tokens:", tokenize(text))
    for pairs in (False, True):
        print("\nWords and adjacent pairs" if pairs else "\nWords only")
        print("Counts:", dict(features(text, pairs)))
        label, matches = classify(text, pairs=pairs)
        for score, sentence, example_label in matches[:2]:
            print(f"{score:.3f} similarity | {example_label:8} | {sentence}")
        print("Predicted opinion about greasiness:", label)
