# Ethiopian Skincare Price & Trust

Meti Assefa · Data engineering portfolio project · Product catalog, reviews and matching

**Can a shopper in Addis Ababa compare prices for the same sunscreen across sellers and see how reviewers with oily skin rated it?**

The planned demo will connect local offers in Ethiopian birr with product reviews grouped by skin type. Global ratings will be labeled by source and shown with review counts. They cannot stand in for Ethiopian buyers' experiences.

## Compare ingredients with reviewer ratings

After building the review catalog, run these commands. The first checks a product against two example preferences and shows matching review statistics. The second refreshes `data/sunscreen_ingredients.csv` and `data/sunscreen_ingredients.db` for all sunscreen candidates. Both read the March 2023 catalog without changing it.

```powershell
python script/ingredients.py --product P454383 --skin oily --tone deep --prefer glycerin --avoid fragrance
python script/ingredients.py --export
```

The skin filters apply to reviews only. The ingredient list belongs to the catalog product. The parser keeps the ingredient order, labels and percentages where available. For example, it keeps the comma in 1,2-Hexanediol and attaches a standalone percentage to the preceding ingredient. Normalization handles selected aliases such as Parfum and Fragrance. It does not establish chemical equivalence for arbitrary names.

Repeat `--prefer` or `--avoid` for additional ingredients. Quote names containing spaces. Both flags check exact normalized names, including names without research notes. A missing match cannot establish that a product is free of an ingredient. Multiple sections need manual review because they can describe several formulas. The parser excludes optional ingredients after “may contain”. Check the current package before relying on a match.

The [SQLite knowledge base](research/ingredient_knowledge.sql) stores 14 curated notes with source links and dates. The `ingredient_report` view uses `LEFT JOIN` to keep unfamiliar ingredients and a status row for every product with an unusable formula. The report shows research coverage separately from review ratings. Neither notes nor preferences change the ranking.

Try this query in `data/sunscreen_ingredients.db` to see how many entries have a research note for each product. A missing formula has zero entries and a status explaining why. Edit the SQL source and rerun the export to update the generated database.

```sql
SELECT product_id, parse_status, COUNT(position) AS entries,
       COUNT(research_note) AS entries_with_notes
FROM ingredient_report
GROUP BY product_id, parse_status
ORDER BY product_id;
```

## Match a product description

After building the local catalog below, try this fictional listing. Omit the quoted description to enter one at a prompt.

```powershell
python script/product_matching.py "Supergoop Unseen Sunscreen SPF40 20ml Price 2500 birr" --limit 2
```

The matcher extracts metric size (mL or g), SPF including a trailing plus, PA grade and explicit ETB amounts. Amounts may include fees or older prices. It scores the remaining name words using cosine similarity. Compatible candidates appear first, followed by other suggestions in descending name similarity.

The 20 mL mini fits the listing. The 73.9 mL product gets a perfect name score but conflicts on size. Missing or ambiguous sizes require review. The checks cannot verify shade, formulation, multipacks or identity. The script runs read-only and leaves the final link to a person.

## Search the review catalog

The catalog works independently of Telegram. Use Python 3.12 and download version 2 of [Nady Inky’s Sephora Products and Skincare Reviews](https://www.kaggle.com/datasets/nadyinky/sephora-products-and-skincare-reviews/versions/2) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Save the ZIP as `data/sephora-v2.zip` without extracting it. From the project root, run the first command once, then change the filters on the second.

```powershell
python script/catalog.py --build
python script/catalog.py --query sunscreen --skin oily --tone deep --minimum 5
python script/catalog.py --breakdown P454380
```

The importer filters the March 2023 catalog to skincare, normalizes reviewer labels, and aggregates 1–5 star review counts into `data/catalog.db`. It retains unrated products in the products table. The search shows rated products only. Remove either reviewer filter to broaden the group. The minimum applies to the number of matching reviews for each result.

### How to read the ranking

Search defaults to `--rank confidence`. It ranks products by the lower end of a conservative 95% confidence interval for their mean stars. Use `--rank mean` for the observed average or `--rank count` for popularity. The search scores all eligible products before selecting ten. Ties use review count, then product ID.

For example, in the oily and deep sunscreen search above, a 4.67 average from 36 reviews has a lower bound of 3.76. A 4.80 average from five reviews has a lower bound of 2.37. The larger group ranks higher in this comparison. Both averages remain visible.

Use `--breakdown PRODUCT_ID` to compare reported skin types in descending order of their observed means. Missing skin types appear last. Optionally add `--tone deep` or `--minimum 10`. Positive shares count four or five stars, negative shares count one or two and three-star reviews remain in the denominator.

For a 1–5 rating, the mean equals one plus the four shares reaching at least 2, 3, 4 and 5 stars. The [Dvoretzky–Kiefer–Wolfowitz confidence band](https://stat.cmu.edu/~larry/%3Dstat700/Lecture13.pdf#page=2) gives each share a simultaneous margin of `sqrt(log(40) / (2 * n))` for a group with n reviews. Clip each endpoint to [0, 1], then sum the lower or upper endpoints and add one. These intervals assume independent, identically distributed reviews within a group. They cover individual groups without adjusting for comparisons across products. Selection bias, repeated reviewers and overlapping product variants can limit interpretation.

For a product, the mean equals the sum of stars times their counts divided by the total count. A missing skin type or tone is labeled unknown. Each row counts as a review, so totals need not equal unique people. A rating reflects a reviewer's experience. The dataset alone cannot establish skin suitability, current formulas or Ethiopian availability.

To test without downloading any external data, run `python -m pytest -q tests/test_catalog.py` after installing the project dependencies. The test builds a small fictional archive and checks reruns, invalid ratings and combined filters.

## Explore review language

Start with [the review analysis lab](research/review-analysis.md). The first command explains a fictional sentence offline. The second streams the local ZIP and reports English phrase matches for one reviewer group.

```powershell
python script/review_analysis.py --text "No white cast, but it feels greasy."
python script/review_analysis.py --product P454380 --skin oily --tone deep
```

These are exploratory rules. A phrase can refer to a different product, and an unrecognized phrase can hide a real opinion. The counts do not change any product rankings. The product report prints aggregates and stores no review bodies.

### Lab 2 · How word order changes a prediction

Run both commands from the project root. They use six fictional examples, require no downloads and leave the catalog unchanged.

```powershell
python script/text_features.py --text "This sunscreen feels smooth, not greasy."
python script/text_features.py --text "This sunscreen feels greasy, not smooth."
```

Compare the two closest examples in each run. Word counts lose the distinction between the two sentences. Adding adjacent word pairs preserves which word follows “not”. The classifier uses TF-IDF and cosine similarity to find the nearest example. Similarity measures shared wording. It cannot tell you how likely the prediction is to be correct.

Try “It is expensive” and inspect why the classifier can assign an opinion about greasiness without seeing that aspect. Common words alone can produce a match. This teaching model assumes the input already discusses greasiness.

## Catalog coverage

| Metric | Version 2 |
| --- | ---: |
| Skincare products | 2,420 |
| Brands | 143 |
| Products with ratings | 2,351 |
| Products with an ingredients field populated | 2,286 |
| Review rows | 1,094,411 |
| Reviews with both skin fields populated | 918,590 |

These are counts from the local import. Source labels are retained, including uncommon or ambiguous terms. Mini and full-size products can have separate IDs and potentially overlapping reviews. Avoid adding their counts together to estimate unique reviewers.

## What makes two offers comparable?

Imagine two fictional posts for the same formula.

| Post | Pack price | Price per 100 ml |
| --- | ---: | ---: |
| 50 ml · ዋጋ 1,500 ብር | 1,500 ETB | 3,000 ETB |
| 75 ml · 1,950 ETB | 1,950 ETB | 2,600 ETB |

The smaller pack costs less upfront. The larger pack costs 400 ETB less per 100 ml. If the size is missing, the pack price still matters, but the unit price stays unknown. Different formulas or SPF variants should be compared separately.

### Try the offline price comparison

Run these commands from the project folder in PowerShell with the virtual environment active. Both examples use fictional data and work without Telegram or the review catalog.

```powershell
python -m sqlite3 :memory: (Get-Content -Raw research/missing-prices.sql)
python script/price_comparison.py research/example-offers.csv
```

The [SQL exercise](research/missing-prices.sql) counts five listings, three known prices and two missing prices. The average of the three known prices is 2,433.33 ETB. In the separate [comparison example](research/example-offers.csv), Shop B ranks first at 2,600 ETB per 100 ml. Shops C and D stay visible without a rank because one lacks a price and the other lacks a size.

For a private comparison, copy the CSV into `private/` and replace the examples with reviewed offers from the same time period. Use one row per offer and keep the header unchanged.

- Assign the same `variant_id` only after checking the brand, formula, SPF, tint and other variant details. Pack sizes can vary. Use a shop code in `seller`.
- Enter a positive `size` with `unit` set to `ml` or `g`. Leave both blank for an unknown size. Enter the pack price in `price_etb` without currency labels or thousands separators. Leave an unknown price blank.
- Rank 1 means the lowest known unit price within that variant and unit in the supplied file. Ties share a rank. A single comparable offer also gets rank 1. The report cannot establish the lowest price in the wider market.

The [comparison query](script/price_comparison.sql) runs in memory. The command leaves your CSV and catalog unchanged.

## First milestone

Use the [channel audit](research/channel-audit.md) to choose a category based on observable prices and product details. Sunscreen is a candidate.

## Profile a local snapshot

Run `python script/data_profiling.py` from the project root with the virtual environment active. It reads data/telegram.db in read-only mode and writes aggregate results to data/profile.csv. Both files stay outside Git. Source numbers are assigned by sorted channel ID within this snapshot and are independent of the audit codes.

Each row in the database represents a message. A media album may span several messages. Price hits require a number and a currency marker. The two price percentages use all messages and nonblank messages respectively. Skincare hits use a small bilingual keyword list. Neither rule checks whether a price belongs to a specific product. Repeated text counts nonblank occurrences after the first, ignoring surrounding whitespace. The overall row also counts repeats across channels.

### Reading the time range and missing text

The historical importer requests up to 100 recent messages per enabled channel per run. SQLite retains previously stored keys across runs. The profile covers all stored rows. First and last dates are observed publication dates in Addis Ababa time (EAT). The CSV also preserves UTC timestamps. These dates do not establish uninterrupted coverage or a shared sampling window.

Text analysis uses only nonblank rows. The report keeps media without captions separate from rows with neither text nor media. Both remain in the database with unknown prices. An album link requires a shared channel and Telegram group ID. The profiler counts uncaptioned media with text elsewhere in the same album without copying text or prices to those rows.

Older snapshots lack group IDs. The next authorized import adds the column and fills missing IDs for messages encountered again. Zero confirmed links can mean metadata is unavailable. Never infer album membership from adjacent timestamps.

## Local setup

### Git attribution

Use an email linked to your GitHub account or the noreply address shown in
[GitHub email settings](https://github.com/settings/emails). On a fresh clone,
review the [local hooks](.githooks) and enable them with
`git config --local core.hooksPath .githooks`. If you use other hooks, integrate
the check with those first. Run `git hook run pre-commit` to test your identity
without creating a commit. The hooks reject common placeholder names and email
domains before ordinary commits and merges. They cannot verify account ownership.

### Python environment

Use Python 3.12. In PowerShell, run these commands from the project folder on a fresh checkout.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

In VS Code, run **Python: Select Interpreter** from the command palette and choose `.venv\Scripts\python.exe`. In PowerShell, optionally run `.\.venv\Scripts\Activate.ps1` to use the shorter `python` command for that terminal session.

Telethon will read eligible channels, pandas will summarize listings, python-dotenv will load local settings and pytest will run tests. You can check imports offline without Telegram credentials.

```powershell
.\.venv\Scripts\python.exe -c "import telethon, pandas, dotenv, pytest"
```

## Telegram credentials

On a fresh checkout, copy `.env.example` to `.env` if it does not already exist. Follow [Telegram's app registration guide](https://core.telegram.org/api/obtaining_api_id) and put the numeric API ID and API hash in `.env`. Keep login codes and passwords out of both files. Keep session files private.

## Telegram ingestion demo

In your own test broadcast channel with a username, publish a synthetic text post such as `DEMO P001 1500 birr`. Replace the example handle below with yours.

```powershell
.\.venv\Scripts\python.exe script/ingest.py "@your_demo_channel"
.\.venv\Scripts\python.exe -m pytest -q tests/test_ingest.py
```

The importer scans the latest 20 messages once. It accepts plain, original demo posts with a P code, three digits and a positive whole price up to 99999 in birr, ETB or ብር. It stores structured observations in data/demo.db. Rerun to check duplicate counts. Only edits observed during a scan can be recorded.

## How the demo will be evaluated

- Replay a batch and count duplicate listings by channel and message ID.
- Compare extracted prices against hand labels, including posts with no stated price. Report how often the parser supplies a price when it should leave it unknown.
- Manually check accepted catalog matches and report both the fraction correct and the fraction of listings matched.

[Roadmap](ROADMAP.md) · [Source decisions](SOURCES.md) · [Session log](PROGRESS.md)
