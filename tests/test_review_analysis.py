from zipfile import ZipFile

import pytest

from script.review_analysis import analyze, report


@pytest.mark.parametrize("text, expected", [
    ("No white cast, but feels greasy.", {"white cast": "positive", "greasiness": "negative"}),
    ("I hate the white cast.", {"white cast": "negative"}),
    ("It DOESN’T leave a white cast!", {"white cast": "positive"}),
    ("I have oily skin.", {}),
    ("Is it greasy?", {"greasiness": "unclear"}),
    ("I like the packaging.", {}),
    ("The texture.", {"texture": "unclear"}),
    ("It feels greasy at first but later it's not greasy.", {"greasiness": "mixed"}),
    ("It absorbs quickly and feels lightweight.", {"absorption": "positive", "texture": "positive"}),
    ("It is not very hydrating.", {"hydration": "negative"}),
    ("It didn't break me out. It stings my eyes.", {"breakouts": "positive", "irritation": "negative"}),
])
def test_aspect_labels(text, expected):
    assert analyze(text)[0] == expected


def test_review_counts_and_missing_text(tmp_path):
    archive = tmp_path / "reviews.zip"
    with ZipFile(archive, "w") as z:
        z.writestr("reviews_a.csv", (
            "product_id,skin_type,skin_tone,review_text,rating\n"
            "P1,Oily,Deep,No white cast. No white cast!,1\n"
            "P1,oily,deep,Feels greasy but no white cast,5\n"
            "P1,oily,deep,It arrived today.,3\n"
            "P1,oily,deep,,4\n"
            "P2,oily,deep,Feels greasy,5\n"
            "P1,dry,deep,Feels greasy,5\n"
            "P1,oily,fair,Feels greasy,5\n"
        ))
        z.writestr("reviews_b.csv", (
            "product_id,skin_type,skin_tone,review_text,rating\n"
            "P1,oily,deep,Leaves a white cast,5\n"
        ))
    totals, counts = report(archive, "P1", "oily", "deep")
    assert totals == {"matched": 5, "with_text": 4, "any_aspect": 3}
    assert counts["white cast"] == {"positive": 2, "negative": 1}
    assert counts["greasiness"] == {"negative": 1}
    assert report(archive, "P0")[0]["matched"] == 0
