from atlas.synonyms import expand_query


def test_employees_gets_the_filings_wording():
    q = expand_query("How many employees does Kroger have?")
    assert q.startswith("How many employees does Kroger have?")
    assert "team members" in q and "associates" in q


def test_net_income_gets_net_earnings():
    assert "earnings" in expand_query("Which earned more net income, Costco or Target?").split()


def test_unrelated_question_is_unchanged():
    q = "What were Walmart's total revenues in fiscal 2026?"
    assert expand_query(q) == q


def test_words_already_in_the_question_are_not_repeated():
    q = expand_query("How many team members did Target employ?")
    assert q.lower().count("team") == 1