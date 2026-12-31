-- From PowerShell with the project environment active, run
-- python -m sqlite3 :memory: (Get-Content -Raw research/missing-prices.sql)
--
-- These are fictional prices for practicing SQL, in ETB.
-- Predict the denominator of AVG before running the query.
-- Then replace each numeric price with NULL. What happens to the average?
WITH listings(product, price_etb) AS (
    VALUES ('CeraVe', 2500),
           ('Nivea', NULL),
           ('Eucerin', 3000),
           ('Aveeno', NULL),
           ('Cetaphil', 1800)
)
SELECT COUNT(*) AS listings,
       COUNT(price_etb) AS priced,
       COUNT(*) - COUNT(price_etb) AS missing,
       ROUND(AVG(price_etb), 2) AS average_etb
FROM listings;
