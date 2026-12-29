import math

from script.text_features import classify, features, fit, tokenize


def test_contractions_and_negation():
    assert tokenize("IT’S greasy!") == ["it", "is", "greasy"]
    assert classify("It isn't greasy.")[0] == "positive"
    assert classify("It's greasy.")[0] == "negative"


def test_word_order_changes_the_label():
    a = "This sunscreen feels smooth, not greasy."
    b = "This sunscreen feels greasy, not smooth."
    assert features(a, False) == features(b, False)
    assert classify(a, pairs=False)[0] == "unclear"
    assert classify(a)[0] == "positive"
    assert classify(b)[0] == "negative"


def test_document_frequency_and_unseen_words():
    examples = [("very very greasy", "negative"), ("never greasy", "positive")]
    idf, _ = fit(examples, pairs=False)
    assert idf["greasy"] == 1
    assert idf["very"] == 1 + math.log(3 / 2)
    assert classify("fast delivery", examples) == ("unclear", [])
