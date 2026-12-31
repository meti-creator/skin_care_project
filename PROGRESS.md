# Progress

## 2026-12-31 · Git attribution

Corrected the repository's local author settings and added checks for placeholder author and committer identities before commits and merges. Earlier published commits retain their original authorship.

## 2026-12-31 · Comparing pack prices

Added a [missing price exercise](research/missing-prices.sql) and an [offline comparison command](script/price_comparison.py) for reviewed CSV offers. The fictional example shows how a higher pack price can buy more product per birr. Tested ties, missing values, separate variants and measurement units, and invalid rows. The next step is to check exact variants and pack sizes on a permitted sample of local offers.

## 2026-12-30 · Git workflow

Recorded the [project workflow](AGENTS.md) for future Codex sessions. Each new task gets a descriptive branch. Completed work goes through offline tests, a merge commit and a verified push to GitHub main.

## 2026-12-30 · SQL relationships and joins

Added a [hands-on join exercise](research/ingredient-joins.sql) using the local sunscreen database. Compared ingredient rows with their optional research notes. For P454383, a left join keeps all 45 entries and an inner join returns the five with matching notes. A missing note leaves the ingredient's role unknown in our data.

## 2026-12-30 · Ingredient knowledge base

Replaced three hard-coded notes with 14 source-linked SQLite records and added exact ingredient preference checks. The export preserved all 123 sunscreen IDs and 4,063 parsed entries. Research notes matched 440 entries across 115 IDs. Six IDs lacked usable formulas and two parsed lists had no matching notes. Checked one product against the manufacturer's page and recorded a naming difference in SOURCES.md. All 41 offline tests passed. Next, compare a sample of ingredient flags with current local packaging before considering a ranking adjustment.

## 2026-12-30 · Ingredient and review report

Exported 123 sunscreen candidates from the catalog. Parsed 114 lists and three more with optional sections excluded. Three were missing and three had multiple sections. Added exact ingredient notes for glycerin, dimethicone and fragrance alongside the existing reviewer statistics. Next, validate a sample against current labels before expanding the notes.

Restored the two helper functions needed by the offline album tests while keeping the single-channel prompt. All 39 tests passed.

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
111
Next session, check one channel's rules and pilot the audit on up to 20 posts. Record one difficult pricing example in your own words without identifying details.
