-- Run from the project folder in PowerShell with the virtual environment active.
-- python -m sqlite3 data/sunscreen_ingredients.db (Get-Content -Raw research/ingredient-joins.sql)
--
-- One formula can have many ingredient rows. Each row is identified by
-- (product_id, position). A standardized name can match at most one note
-- because ingredient_notes.normalized is its primary key.
--
-- 1. Run this query as written. Which ingredients have no matching role?
-- 2. Change LEFT JOIN to INNER JOIN. Predict which rows will remain, then run it.
-- 3. Remove the position filter to compare the two joins on the whole formula.
-- 4. Try a second product by changing the ID to P456392.
SELECT p.position, p.normalized, n.role
FROM product_ingredients AS p
LEFT JOIN ingredient_notes AS n
    ON p.normalized = n.normalized
WHERE p.product_id = 'P454383'
  AND p.position IN (1, 5, 8, 25)
ORDER BY p.position;
