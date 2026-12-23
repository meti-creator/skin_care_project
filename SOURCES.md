# Source decisions

All external sources are pending review. No external data is included in this repository.

| Candidate | Intended use | Check before use |
| --- | --- | --- |
| Public Telegram seller channels | Product, variant, size, price, date and seller code | Platform and channel rules for access, automation, retention, publication and AI processing |
| Sephora products and reviews on Kaggle | Product matching and rating aggregates by skin type | Dataset version, license, original rights, available fields and overlap with local offers |
| Open Beauty Facts | Product identifiers and ingredients | Database and image licenses, attribution, redistribution and coverage |

For each review, record the terms link, review date, allowed uses, restrictions and decision. Skip sources where the intended use is unclear until resolved.

## Data handling

[Telegram API terms, section 1.5](https://core.telegram.org/api/terms) restrict AI and machine learning uses. Keep Telegram content out of the planned LLM and embedding workflows. Review collection and reuse separately before ingestion.

Keep credentials, session files and private research outside Git. Collect no buyer details, comments, personal names or phone numbers. Exclude or redact contact information before persistent storage, including logs and failed records. Preserve only the permitted payload in bronze. Defer images until rights and privacy checks are complete.

Use synthetic examples in public documentation until publication rights are confirmed. A price outlier alone cannot establish authenticity.
