-- Run against data/catalog.db. Product IDs include separate sizes and variants.
WITH per_product AS (
    SELECT p.product_id,
           CASE WHEN p.name LIKE '%sunscreen%' OR p.subcategory LIKE '%sunscreen%'
                  OR p.product_type LIKE '%sunscreen%' THEN 1 ELSE 0 END AS sunscreen,
           COALESCE(SUM(r.reviews), 0) AS all_reviews,
           SUM(CASE WHEN r.skin_type = 'oily' THEN r.reviews ELSE 0 END) AS oily,
           SUM(CASE WHEN r.skin_type = 'oily' AND r.skin_tone = 'deep'
                    THEN r.reviews ELSE 0 END) AS oily_deep
    FROM products p LEFT JOIN rating_counts r USING (product_id)
    GROUP BY p.product_id
),
thresholds(minimum) AS (VALUES (1), (5), (10))
SELECT minimum,
       SUM(all_reviews >= minimum) AS all_products,
       SUM(oily >= minimum) AS oily_products,
       SUM(oily_deep >= minimum) AS oily_deep_products,
       SUM(sunscreen AND all_reviews >= minimum) AS sunscreens,
       SUM(sunscreen AND oily >= minimum) AS oily_sunscreens,
       SUM(sunscreen AND oily_deep >= minimum) AS oily_deep_sunscreens
FROM per_product CROSS JOIN thresholds
GROUP BY minimum ORDER BY minimum;
