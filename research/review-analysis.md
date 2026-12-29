# Lab 1 · What does a star rating leave out?

Start in the project root with Python 3.12. The first exercise needs no dataset. The product report uses the [local catalog archive](../README.md#search-the-review-catalog).

## Predict the output

Suppose someone gives a sunscreen five stars and writes “No white cast, but it feels greasy.” Would a customer who dislikes a greasy finish want to know about that second clause?

Run this command and compare your prediction with the matched phrases.

```powershell
python script/review_analysis.py --text "No white cast, but it feels greasy."
```

**Natural language processing (NLP)** is the broader task of working with human language computationally. **Sentiment analysis** estimates the attitude expressed in language. A document-level classifier assigns an opinion to the entire review. **Aspect-based sentiment analysis** asks what feature each opinion describes and how the reviewer feels about that feature.

Here, white cast and greasiness are the aspects. The phrase “no white cast” expresses a favorable outcome. “Feels greasy” expresses an unfavorable one under our labeling convention. We chose those conventions. Another reviewer might prefer a richer finish.

## Trace the code

Open [review_analysis.py](../script/review_analysis.py) and start at `analyze()`.

1. **Normalize.** Convert letter case and curly apostrophes. Preserve words like “no” and “never”. Removing these as common words would reverse some meanings.
2. **Segment.** Split on selected punctuation and contrast words such as “but”. A short clause reduces the chance of transferring one opinion to another topic.
3. **Find the aspect.** Each entry in `RULES` has a topic expression and two opinion expressions. In a regular expression, `|` means alternatives and `?` makes the previous item optional. For example, `leaves?` matches “leave” and “leaves”.
4. **Keep evidence.** The named groups `positive` and `negative` identify which expression matched. `match.group()` gives the words, and `match.lastgroup` gives the label. The command for a user-provided sentence prints both.
5. **Combine evidence.** Two favorable mentions in one review count once. Opposite opinions about one aspect give a mixed label. A topic with no clear opinion gets an unclear label. If a review gives both unclear and clear evidence, the clear evidence wins.
6. **Aggregate.** The `report()` function streams archived reviews. It filters by product and optional reviewer attributes, calls `analyze()`, and increments a counter for each detected aspect. It never uses the numerical rating to predict the label.

Try changing one phrase at a time. Predict what the program will do before each run.

| Fictional review | Expected output for greasiness |
| --- | --- |
| I have oily skin. | No match |
| Is it greasy? | Unclear |
| It feels greasy. | Negative |
| It does not feel greasy. | Positive |
| It feels greasy at first, but later it is not greasy. | Mixed |

## Read the denominators

```powershell
python script/review_analysis.py --product P454380 --skin oily --tone deep
```

The archive scan can take a minute. The ratings table stores counts that cannot reconstruct the words. This command reads only the original archive and keeps the results in memory.

- **Matched** counts rows that pass the product and reviewer filters.
- **With text** excludes blank review bodies. Titles are excluded.
- **Any recognized aspect** counts each written review at most once across all seven topics.
- **Mentions** counts reviews per aspect. One review can contribute to several rows.

Divide recognized reviews by written reviews to get coverage. A high coverage rate alone tells you nothing about whether the predictions are correct. A missing match could mean silence, an unfamiliar spelling, a synonym, or another language.

## Evaluate one decision by hand

Focus on a single question. Does this review complain about a white cast **from the current product**? Count a prediction as yes only if the white cast label is negative or mixed. In the following teaching set, the gold label is our intended interpretation. The examples are fictional and deliberately chosen to illustrate errors.

| Review | Gold | Rule | Outcome |
| --- | --- | --- | --- |
| It leaves a white cast. | Yes | Yes | True positive |
| I hate the white cast. | Yes | Yes | True positive |
| It left a slight white cast. | Yes | Yes | True positive |
| My cheeks look chalky and pale after applying it. | Yes | No | False negative |
| My old sunscreen leaves a white cast. This one is clear. | No | Yes | False positive |
| No white cast. | No | No | True negative |
| Does it leave a white cast? | No | No | True negative |
| I like the bottle. | No | No | True negative |

**Precision** asks how many flagged complaints were correct. Here it is 3 ÷ (3 + 1) = 75%.

**Recall** asks how many actual complaints were found. Here it is 3 ÷ (3 + 1) = 75%.

**F1** is the harmonic mean of precision and recall. Here it is 75%. The numbers describe eight teaching examples only. A real evaluation requires independently labeled reviews held apart from the examples used to write the rules.

## Your first experiment

Try “This sunscreen looks chalky on me” and “It never looks chalky on me”. Write down both expected labels. Add tests for both in [test_review_analysis.py](../tests/test_review_analysis.py), then extend the white cast expressions. Check that the original examples still pass.

```powershell
python -m pytest -q tests/test_review_analysis.py
```

The old-product example is a different problem. The words express a negative opinion, but identifying which product they describe requires target attribution. Adding more sentiment words alone will not solve it.
