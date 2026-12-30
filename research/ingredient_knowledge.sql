-- Loaded into a fresh SQLite database for each report or export.
PRAGMA foreign_keys = ON;

CREATE TABLE sources (
    source_id TEXT PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    checked_on TEXT NOT NULL
);
INSERT INTO sources VALUES
    ('moisturisers', 'https://dermnetnz.org/topics/emollients-and-moisturisers', '2026-12-30'),
    ('uv_filters', 'https://dermnetnz.org/topics/topical-sunscreen-agents', '2026-12-30'),
    ('aad', 'https://www.aad.org/public/everyday-care/sun-protection/shade-clothing-sunscreen/choosing-right-sunscreen', '2026-12-30');

-- One concise reference note per normalized name. Roles describe possible uses.
CREATE TABLE ingredient_notes (
    normalized TEXT PRIMARY KEY CHECK (normalized = lower(trim(normalized)) AND normalized <> ''),
    role TEXT NOT NULL,
    research_note TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources
);
INSERT INTO ingredient_notes VALUES
    ('glycerin', 'Humectant', 'Helps attract and retain water in the outer skin layer.', 'moisturisers'),
    ('dimethicone', 'Occlusive', 'Can reduce water loss from the skin surface.', 'moisturisers'),
    ('glyceryl stearate', 'Emollient', 'Can soften and smooth the skin surface.', 'moisturisers'),
    ('lanolin', 'Emollient', 'Can soften and smooth the skin surface.', 'moisturisers'),
    ('urea', 'Humectant', 'Can retain moisture and may sting on cracked skin.', 'moisturisers'),
    ('avobenzone', 'UV filter', 'Absorbs UVA.', 'uv_filters'),
    ('homosalate', 'UV filter', 'Absorbs some UVB.', 'uv_filters'),
    ('octisalate', 'UV filter', 'Absorbs some UVB.', 'uv_filters'),
    ('octocrylene', 'UV filter', 'Absorbs UVB and some short-wave UVA.', 'uv_filters'),
    ('octinoxate', 'UV filter', 'Absorbs UVB.', 'uv_filters'),
    ('zinc oxide', 'Mineral UV filter', 'Can provide UVA and UVB coverage.', 'uv_filters'),
    ('titanium dioxide', 'Mineral UV filter', 'Can provide UVB and some UVA coverage.', 'uv_filters'),
    ('fragrance', 'Sensitive skin consideration', 'The AAD suggests avoiding fragrance in sunscreen for sensitive skin.', 'aad'),
    ('oxybenzone', 'Sensitive skin consideration', 'The AAD suggests avoiding oxybenzone in sunscreen for sensitive skin.', 'aad');

CREATE TABLE formulas (
    product_id TEXT PRIMARY KEY,
    parse_status TEXT NOT NULL
);
CREATE TABLE product_ingredients (
    product_id TEXT NOT NULL REFERENCES formulas,
    position INTEGER NOT NULL CHECK (position > 0),
    original TEXT NOT NULL,
    normalized TEXT NOT NULL,
    percent TEXT,
    PRIMARY KEY (product_id, position)
);

-- Keep products with missing formulas and ingredients with no research note.
CREATE VIEW ingredient_report AS
SELECT f.product_id, f.parse_status, p.position, p.original, p.normalized, p.percent,
       n.research_note, s.url AS source, n.role, s.checked_on
FROM formulas AS f
LEFT JOIN product_ingredients AS p USING (product_id)
LEFT JOIN ingredient_notes AS n USING (normalized)
LEFT JOIN sources AS s USING (source_id);
