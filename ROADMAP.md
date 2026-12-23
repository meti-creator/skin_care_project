Ethiopian Skincare Price & Trust Platform: Roadmap

Owner: Meti Assefa
Started: December 2026

1. The problem

In Ethiopia, much of skincare and haircare is sold through Telegram channels. Buyers face three problems:

Which product is right for my skin? Reviews and ingredient information are scattered and mostly written for other markets.
Am I paying a fair price? The same product is sold by many sellers at very different prices, and there's no easy way to compare.
Is it the real product? Counterfeit skincare is a known problem, and fakes can harm people's skin.
2. The goal

Build a platform that helps Ethiopian buyers get the right product, at a fair price, and the real thing.

One-sentence pitch: A data platform that collects skincare listings from Ethiopian Telegram channels, matches them to global reviews and ingredients, and tells buyers which products suit their skin, where they're cheapest, and when something looks suspicious.

Example question it answers: "I have oily skin. Which sunscreen should I buy in Addis, where is it cheapest, and is this price normal?"

3. How it works (architecture)
Collect: read posts from public Telegram skincare channels, live and from history
Stream: send posts through Redpanda into the bronze layer in SeaweedFS (raw, untouched)
Extract: pull brand, product, size and price out of messy Amharic/English posts
Match: link each listing to a product in a global catalog (reviews and ingredients)
Model: build clean silver and gold tables (prices, sellers, review scores by skin type)
Answer: dashboard, then a Telegram bot, then an AI assistant, then trust checks
4. Part 1: the MVP (about 6 weeks)

MVP goal: a working demo for one product type (likely sunscreen) that shows which products are available in Addis, where, at what price, and how they're reviewed for each skin type.

Phase 0: Setup and research (3–4 days)

Intention: understand the real data and the rules before writing code.

Find 5–10 public Telegram skincare/haircare channels
For each channel note: name, posts per day, % of posts with a written price, main products, language
Choose the first product type: the one that appears most often with clear prices
Copy 5–10 real posts (remove phone numbers and names)
Explore the Sephora products & reviews dataset (Kaggle) and Open Beauty Facts: fields and license
Get Telegram API keys
Create the GitHub repo; reuse Docker setup (Redpanda, SeaweedFS)
Write SOURCES.md: each source, its rules, what we collect and what we never collect

Tools: Telegram, Kaggle, Git, Docker
You learn: evaluating data sources, data ethics, project setup
Done when: channel list, sample posts, chosen product type, SOURCES.md, empty repo running

Phase 1: Telegram ingestion (1–1.5 weeks)

Intention: reliably capture every listing, so nothing is lost and nothing is duplicated.

Collector reads past posts (backfill) and new posts (live)
Posts go to Redpanda topic telegram.posts.raw
Bronze writer saves posts to SeaweedFS by date; images saved too
Deduplicate by channel + message ID
Bad posts go to a dead-letter queue

Tools: Telethon, Redpanda, SeaweedFS, boto3
You learn: Telegram API, reusing streaming patterns, deduplication
Done when: posts from all chosen channels appear in bronze, and rerunning creates no duplicates

Phase 2: Global catalog (4–5 days)

Intention: know what real products exist, with their reviews and ingredients.

Load Sephora products and reviews, plus Open Beauty Facts, into bronze
Clean into silver tables for the chosen product type

Tools: pandas or DuckDB, boto3
You learn: batch loading, cleaning, joining datasets
Done when: a clean product table with review scores by skin type exists

Phase 3: Extraction (1.5 weeks)

Intention: turn messy posts into structured data: brand, product, size, price.

Rules (regex) for prices: "ዋጋ 1500 ብር", "1,500br", "1500 ETB"
LLM for brand, product and size
Missing price is recorded as unknown, never guessed
Hand-label ~100 posts and measure accuracy

Tools: regex, an LLM API, a labeled test set
You learn: NLP on Amharic/English, LLM extraction, evaluation
Done when: extraction runs on all posts with a measured accuracy number

Phase 4: Matching (1 week)

Intention: know that "LRP Anthelios 50ml" in a post is a specific product in the catalog.

Normalize names, sizes and brands
Fuzzy matching and embeddings to find the best catalog match
Compare prices fairly per 100 ml
Measure match accuracy on labeled pairs

Tools: rapidfuzz, sentence embeddings
You learn: entity resolution
Done when: most listings are linked to a catalog product, with a measured accuracy

Phase 5: The first answer (4–5 days)

Intention: deliver something a real person can use.

Gold table: product, seller, price, price per 100 ml, review score, skin-type rating
Simple dashboard to search and compare
README with problem, architecture, decisions, results and a demo GIF
Update CV

Tools: DuckDB, dbt, Streamlit
You learn: data modeling, presenting results
Done when: someone can search "sunscreen for oily skin" and see local options with prices

🎯 MVP complete

5. Part 2: growing the platform (one at a time)
Phase 6: Automation and data quality (1 week)

Intention: the platform runs by itself and tells you when something breaks.

Scheduled runs, data tests, freshness checks, alerts
Tools: Dagster, dbt tests
Phase 7: Review intelligence (2 weeks)

Intention: understand why people like or dislike products.

What people praise or criticize ("greasy", "white cast", "broke me out")
Recommendations by skin type and concern
Tools: sentiment and aspect analysis, recommender methods
Phase 8: Price history and alerts (1 week)

Intention: show whether a price is normal, rising or a good deal.

Price trends per product and seller
Telegram bot: "tell me when this drops below X"
Tools: time-series tables, Telegram bot API
Phase 9: AI assistant (1–2 weeks)

Intention: let people ask questions in plain language.

Answers grounded in real reviews and local prices
Tools: RAG with embeddings and an LLM
Phase 10: Trust layer (2–3 weeks)

Intention: help buyers avoid fakes, without accusing sellers.

Flag unusually low prices
Detect stock photos reused across many channels
Buyer's checker: photo of barcode and batch code, then checks against product data and brand patterns
Results shown as evidence and things to verify, never as "this is fake"
Tools: anomaly detection, image fingerprinting, OCR
Phase 11: More product types (ongoing)

Intention: cover more of what Ethiopians buy.

Moisturizers, cleansers, haircare
Same pipeline, more catalog data
6. Principles

Data ethics

Only public channels and product posts
Never collect buyers' names, phone numbers or comments
Respect each source's rules; ask permission when rules forbid collection
Collect slowly and identify the project
Counterfeit signals are warnings to verify, never accusations

Messy data rules

Keep everything raw in bronze
Missing values are recorded as unknown, never invented
Bad records go to a dead-letter queue, never silently dropped
Measure accuracy instead of assuming it

How we work

One small goal per session
I write the code myself, with guidance
End every session with a short recap in PROGRESS.md
Commit after every working step
Finish the MVP before adding features