-- Import one reviewed row per offer. Each variant ID refers to one formula,
-- including its SPF and tint, across pack sizes.
CREATE TABLE offers (
    variant_id TEXT NOT NULL CHECK (trim(variant_id) <> ''),
    seller TEXT NOT NULL CHECK (trim(seller) <> ''),
    size REAL CHECK (size > 0),
    unit TEXT CHECK (unit IN ('ml', 'g')),
    price_etb REAL CHECK (price_etb > 0),
    CHECK ((size IS NULL) = (unit IS NULL))
) STRICT;

-- A missing size or price naturally yields a NULL unit price.
-- Keep full precision for ordering and round only when displaying the result.
CREATE VIEW offer_prices AS
SELECT variant_id, seller, size, unit, price_etb,
       price_etb * 100.0 / size AS etb_per_100
FROM offers;

-- Compare only offers for the same variant in the same measurement unit.
-- Tied sellers share the lowest rank. Unpriced offers stay visible.
CREATE VIEW price_comparison AS
SELECT *,
       CASE WHEN etb_per_100 IS NOT NULL THEN
           DENSE_RANK() OVER (
               PARTITION BY variant_id, unit
               ORDER BY etb_per_100 NULLS LAST
           )
       END AS unit_price_rank
FROM offer_prices;
