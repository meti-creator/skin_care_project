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

## Data handling

[Telegram API terms, section 1.5](https://core.telegram.org/api/terms) restrict AI and machine learning uses. Keep Telegram content out of the planned LLM and embedding workflows. Review collection and reuse separately before ingestion.

Keep credentials, session files and private research outside Git. Collect no buyer details, comments, personal names or phone numbers. Exclude or redact contact information before persistent storage, including logs and failed records. Preserve only the permitted payload in bronze. Defer images until rights and privacy checks are complete.

Use synthetic examples in public documentation until publication rights are confirmed. A price outlier alone cannot establish authenticity.
