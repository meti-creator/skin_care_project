# Lab 3 · When the closest name is the wrong size

Run the previous exercise from the project root.

~~~powershell
python script/text_features.py --text "This sunscreen feels smooth, not greasy."
~~~

The training phrases “smooth not greasy” and “greasy not smooth” share the same words. Both score 0.831 with individual words. The pairs “smooth not” and “not greasy” break the tie. The positive example scores 0.908 and the negative example scores 0.409.

In [text_features.py](../script/text_features.py), find the division by length in `vector()`. This scales each vector to length one. The multiplication and sum in `classify()` then compute cosine similarity directly.

## Work it out by hand

Use the vocabulary [unseen, sunscreen, mini]. The phrases “unseen sunscreen” and “mini unseen sunscreen” become [1, 1, 0] and [1, 1, 1]. Multiply matching positions and add to get 2. The lengths are √2 and √3. The cosine is 2 / (√2 × √3), about 0.816. This is a score for shared wording. It gives no probability that the two packages match.

## Try the catalog

Use the local catalog from [the setup guide](../README.md). Start Python at the project root and run this exercise. It uses simple word counts to make the calculation visible. The query is fictional. The products come from the local Sephora catalog.

~~~python
import math
import re
import sqlite3
from collections import Counter

def words(text):
    return Counter(re.findall(r"[a-z]+|[0-9]+|[+]+", text.lower()))

def cosine(a, b):
    dot = sum(value * b[word] for word, value in a.items())
    lengths = math.hypot(*a.values()) * math.hypot(*b.values())
    return dot / lengths if lengths else 0.0

query = words("Supergoop Unseen Sunscreen SPF 40 PA+++ 20 ml")
db = sqlite3.connect("file:data/catalog.db?mode=ro", uri=True)
rows = db.execute("SELECT product_id, brand, name, size FROM products")
scores = [
    (cosine(query, words(brand + " " + name)), pid, name, size)
    for pid, brand, name, size in rows
]
db.close()
for score, pid, name, size in sorted(scores, reverse=True)[:3]:
    print(f"{score:.3f} | {pid} | {name} | {size}")
~~~

The catalog stores size separately. The score above compares the query with the brand and name alone. It ranks the 73.9 mL package (0.882) above the 20 mL mini (0.825). Inspect the size column before choosing a match.

Try removing “20 ml” from the query. Which package can you identify with certainty now? In a matching pipeline, keep an unknown size unresolved and exclude known size conflicts before comparing prices. Also preserve SPF numbers. The English review tokenizer in the earlier lab strips digits.
