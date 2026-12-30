# Source decisions

External datasets stay outside Git. The review catalog runs independently of the Telegram snapshot.

| Candidate | Intended use | Check before use |
| --- | --- | --- |
| Public Telegram seller channels | Product, variant, size, price, date and seller code | Platform and channel rules for access, automation, retention, publication and AI processing |
| Sephora products and reviews on Kaggle | Local catalog and aggregate ratings | See version and scope below. Local product overlap remains unverified. |
| Open Beauty Facts | Product identifiers and ingredients | Database and image licenses, attribution, redistribution and coverage |

For each review, record the terms link, review date, allowed uses, restrictions and decision. Skip sources where the intended use is unclear until resolved.

## Global review catalog

Reviewed 2026-12-27. [Sephora Products and Skincare Reviews, version 2](https://www.kaggle.com/datasets/nadyinky/sephora-products-and-skincare-reviews/versions/2) by Nady Inky. Kaggle metadata lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The author describes a March 2023 snapshot. Attribution applies to the local filtered and aggregated derivative as well. Keep the original ZIP private and review any third-party rights before redistributing source content.

The catalog keeps skincare product identifiers, brand, name, category fields, size and ingredient strings. It groups valid star ratings by product, reviewer skin type and tone. Reviewer IDs, review text and titles are omitted from SQLite. Source prices are excluded from Ethiopian price comparisons.

The review analysis lab reads the same local Sephora v2 archive. Its product report evaluates English phrases in review bodies and prints grouped counts. It uses no Telegram data, external model or reviewer identifiers. Examples and tests use fictional sentences.

## Review coverage audit · 2026-12-29

[Coverage query](research/review-coverage.sql) counts catalog IDs with enough matching review rows. At ten reviews per ID the March 2023 snapshot contains 108 sunscreen IDs overall, 77 for oily skin and four for oily skin with deep tone. The threshold is illustrative. Sizes can share reviews, and a sunscreen keyword can miss products sold under other names. These counts do not measure Ethiopian availability.

Prioritize exact variants missing from this snapshot. Three leads are [Beauty of Joseon Relief Sun](https://beautyofjoseon.com/products/relief-sun-rice-probiotics-spf50-pa-uk?country=GB), [Neutrogena Clear Face SPF 50](https://www.neutrogena.com/products/sun/clear-face-break-out-free-liquid-lotion-sunscreen-broad-spectrum-spf-50/6811282) and [Black Girl Sunscreen SPF 30](https://blackgirlsunscreen.com/product/black-girl-sunscreen-spf-30/). Verify formula and market, then request a permitted export or aggregate star counts by reviewer group. These are reference links only.

| Candidate | Finding | Decision |
| --- | --- | --- |
| [McAuley Lab Amazon Reviews 2023](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) | Beauty and Personal Care has product IDs and review ratings. No dedicated reviewer skin type or tone in the documented review schema. | Investigate licensing and exact variant coverage for general ratings only. |
| [Olive Young bestseller sample](https://huggingface.co/datasets/monovelab/oliveyoung-global-kbeauty-bestsellers) | The 20-row CSV checked had product-level ratings and no Beauty of Joseon match. | Skip for subgroup analysis. |
| [Ulta skincare reviews](https://www.kaggle.com/datasets/nenamalikah/nlp-ulta-skincare-reviews) | The 4,150 rows cover Dermalogica. CSV headers lack star ratings and reviewer skin fields. | Skip for the missing brands. |
| [Sunskin review database](https://www.kaggle.com/datasets/shamimmoradi2001/sunskin-review-database) | Workbook has ratings, product names and SPF. No reviewer skin type or tone columns. | Skip for subgroup analysis. |

Keep a missing rating unknown. Show overall ratings separately from subgroup results. Never infer reviewer traits from product marketing. Preserve source identifiers and check for cross-posted reviews before combining sources.

## Ingredient notes · 2026-12-30

Ingredient strings and review counts come from the catalog snapshot cited above. [DermNet on moisturisers](https://dermnetnz.org/topics/emollients-and-moisturisers) describes glycerine as a humectant and dimethicone as an occlusive. The [American Academy of Dermatology sunscreen guide](https://www.aad.org/public/everyday-care/sun-protection/shade-clothing-sunscreen/choosing-right-sunscreen) informs the fragrance note for sensitive skin. The notes describe ingredient functions and general considerations. Missing matches cannot establish a fragrance-free formula, and individual suitability cannot be inferred from this list.

The [SQLite reference table](research/ingredient_knowledge.sql) also uses DermNet's moisturiser guide for glyceryl stearate, lanolin and urea. [DermNet's sunscreen overview, Table 2](https://dermnetnz.org/topics/topical-sunscreen-agents) provides UV filter functions and selected alternative names. The AAD guide above also covers oxybenzone. A possible ingredient function cannot establish the finished product's SPF, white cast or individual tolerability.

On 2026-12-30, a spot check of the [Supergoop PLAY Everyday Lotion SPF 50 manufacturer page](https://supergoop.com/products/everyday-sunscreen) found the same four active percentages as the 5.5 fl oz catalog entry. One inactive name differed (dexpanthenol on the page, panthenol in the catalog). Keep the source strings separate. This comparison cannot verify the package sold in Ethiopia.

## Data handling

[Telegram API terms, section 1.5](https://core.telegram.org/api/terms) restrict AI and machine learning uses. Keep Telegram content out of the planned LLM and embedding workflows. Review collection and reuse separately before ingestion.

Keep credentials, session files and private research outside Git. Collect no buyer details, comments, personal names or phone numbers. Exclude or redact contact information before persistent storage, including logs and failed records. Preserve only the permitted payload in bronze. Defer images until rights and privacy checks are complete.

Use synthetic examples in public documentation until publication rights are confirmed. A price outlier alone cannot establish authenticity.
