# Progress

## 2026-12-29 · Product candidate update

One new sunscreen brings the consolidated list to 23 sun-care candidates across 18 brands, plus five other leads. Verified that the private product_candidates CSV and Excel files agree. The original batch is unchanged.

## 2026-12-29 · Screenshot batch 01

Reviewed 24 user-provided screenshots. Recorded 22 sun-care candidates across 17 brands and five additional leads in local CSV and Excel files. No sun-care brand matched the normalized local catalog brand list. No price was visible. The files remain outside Git, and no review links were assigned. Verify uncertain labels and prioritize missing brands for review sourcing.

## 2026-12-29 · Review source audit

Added a read-only coverage query and evaluated potential sources in SOURCES.md. None of the checked samples established new skin-type and tone coverage for the three missing brands. No new ratings were imported. Next, seek exact-variant reviews from willing contributors or authorized brand data exports.

## 2026-12-29 · Product matching prototype

Built and tested a single-listing parser and read-only cosine search. The fictional SPF 40 listing correctly favored the 20 mL mini over a higher-scoring wrong size. All 32 tests passed. Next, label a set of authorized product pairs and measure how often the correct variant appears in the first few results.

## 2026-12-29 · Checking product variants

Practiced size and SPF checks against the two Unseen Sunscreen sizes using fictional listings. At 20 mL and SPF 40 only the mini was compatible. Without a size both needed review. At SPF 50 both conflicted. Next, write and test a small size and SPF parser before connecting it to the name search.

## 2026-12-28 · Cosine similarity

Resumed the word-pair exercise and compared a fictional 20 mL listing against the local product catalog. The closest name had the wrong size. [Lab 3](research/cosine-similarity.md) reproduces the result. Next, practice checking product size and SPF before accepting a match.

## 2026-12-28 · From text to features

Built a standalone exercise on tokenization, word counts, adjacent word pairs, TF-IDF and nearest-neighbor classification. Six fictional reviews illustrate how word order changes the prediction. The example uses no external data and has no effect on the product rankings.

## 2026-12-28 · Aspect-based sentiment analysis

Added an English phrase baseline and a lab covering negation, mixed opinions, precision and recall. For P454380 with oily skin and deep tone, 35 of 36 reviews had text. The rules recognized at least one aspect in 25. Accuracy on real reviews is unmeasured. Verified all eight lab examples and all 19 tests. Next, label an independent review sample before tuning the rules.

## 2026-12-28 · Product ranking and skin type comparisons

Added skin type breakdowns and conservative 95% intervals for the mean star rating. Search now defaults to the lower confidence bound with optional mean and count sorts. Verified the oily and deep sunscreen search and the P454380 breakdown on the local catalog. Seven tests passed. The observed skin type averages were close and their intervals overlapped.

## 2026-12-27 · Global catalog and reviews

Imported the March 2023 Sephora v2 snapshot into a separate local SQLite catalog. All 1,094,411 review rows matched skincare products with valid ratings. Kept 69 products without reviews. Verified a combined skin-type and tone search, SQLite integrity and five automated tests. The archive and database are ignored by Git. Next, check exact variants when matching a small sample of local offers and avoid combining potentially overlapping reviews across sizes.

## 2026-12-25 · Missing text and historical coverage

Refreshed the read-only snapshot profile with local publication dates, text coverage and album context counts. The original snapshot has no album IDs. Future imports can fill missing IDs on replay. Four offline tests passed. No live collection ran during this step.

## 2026-12-25 · Data profiling

Generated a private, aggregate CSV from the local SQLite snapshot in read-only mode. Three tests passed. Next, manually check a permitted sample of keyword matches and misses before choosing a category. Treat missing captions separately from missing prices.

## 2026-12-24 · Channel configuration

Historical ingestion reads private/channels.csv (code,username,enabled). Use yes only for authorized, privacy-safe sources because this prototype stores message text verbatim. All ten candidates default to no. Offline checks covered unavailable channels, aliases and replay.

## 2026-12-24 · Interactive importer

Reproduced the missing channel argument error. The importer now prompts for a username when launched without arguments. Both offline tests passed. Live behavior remains unverified.

## 2026-12-24 · Telegram ingestion demo

Added a bounded import from an owner-created test channel to SQLite. Offline replay, changed price, channel isolation and invalid input checks passed. Live import is untested. Seller ingestion remains pending source review.

## Channel lookup

Updated telegram_connection.py to look up one broadcast channel and disconnect automatically. Five offline cases passed, covering a channel, a user, a supergroup, a failed lookup and empty input.

The first live lookup returned a broadcast channel. Its username differs from the original CH01 entry. Compare numeric IDs before linking the handles. Collection permissions remain pending.

## 2026-12-23 · Telegram configuration

Saved credentials passed local format checks. Git ignores .env and Telegram session files. The first login succeeded according to the local run reported by the project owner. Next, resolve CH01 and check its type before reviewing collection permissions.

## 2026-12-23 · Python environment

Created an isolated Python 3.12.4 environment and pinned dependencies in requirements.txt. The dependency check and offline imports passed. A synthetic price test extracted 1500 from “1500 birr”. Telegram authentication and data collection have not started.

## 2026-12-23 · Phase 1 preparation

Recorded ten unique candidate handles (CH01–CH10) in the private channel list after excluding one duplicate link. Next, verify public access, skincare listings and collection rules, starting with CH01.

## 2026-12-23 · Phase 0

CH01 had 20 product posts and zero non-product posts. The reviewer clarified that product descriptions include written prices such as “1500 birr”. The initial 0% figure was incorrect. Confirm the number of priced posts before calculating coverage.

## 2026-12-22 · Phase 0

Created the local repository, preserved the roadmap and designed a manual channel audit. The first decision is whether enough sellers list the same identifiable products with clear prices. Source permissions and catalog coverage remain unverified.

Next session, check one channel's rules and pilot the audit on up to 20 posts. Record one difficult pricing example in your own words without identifying details.
