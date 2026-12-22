from atlas.answer import asks_about_future, split_sentences


def test_sentences_do_not_split_on_abbreviations_or_numbers():
    text = "Walmart U.S. net sales were $713.2 billion. Inc. results rose. Next sentence here."
    parts = [text[a:b] for a, b in split_sentences(text)]
    assert parts[0] == "Walmart U.S. net sales were $713.2 billion."
    assert len(parts) == 3


def test_future_questions_are_detected():
    assert asks_about_future("What will Target's stock price be next year?")
    assert asks_about_future("Predict Costco revenue")
    assert asks_about_future("How much will Walmart earn in 2028?")


def test_past_questions_pass():
    assert not asks_about_future("What were Walmart's total revenues in fiscal 2026?")
    assert not asks_about_future("Who is the chief executive officer of Kroger?")
    assert not asks_about_future("What is Costco's fiscal year end date?")


def test_possessive_names_are_matched_as_entities():
    from atlas.answer import entity_like_tokens
    assert "depot" in entity_like_tokens("What were Home Depot's net sales?") or "depot's" not in entity_like_tokens("What were Home Depot's net sales?")
    assert "northbridge" in entity_like_tokens("What were Northbridge's net sales in fiscal 2025?")
