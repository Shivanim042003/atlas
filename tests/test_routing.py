from atlas.routing import company_key, route_documents

DOCS = ["costco_fy2026", "homedepot_fy2025", "kroger_fy2026", "target_fy2026", "walmart_fy2026", "walmart_fy2025"]


def test_company_key_strips_year_parts():
    assert company_key("homedepot_fy2025") == "homedepot"
    assert company_key("Walmart-2026") == "walmart"
    assert company_key("home_depot_fy2025") == "homedepot"


def test_names_match_in_several_spellings():
    assert route_documents("Who is the CEO of Kroger?", DOCS) == ["kroger_fy2026"]
    assert route_documents("What did Home Depot report?", DOCS) == ["homedepot_fy2025"]
    assert route_documents("home-depot revenue", DOCS) == ["homedepot_fy2025"]
    assert route_documents("Walmart's total revenues", DOCS) == ["walmart_fy2025", "walmart_fy2026"]


def test_comparison_routes_to_both():
    assert route_documents("Is Costco bigger than Target?", DOCS) == ["costco_fy2026", "target_fy2026"]


def test_no_company_means_no_routing_and_no_partial_word_match():
    assert route_documents("What is the revenue growth?", DOCS) is None
    assert route_documents("Which targeted programs were cut?", DOCS) is None


def test_only_given_documents_are_considered():
    # an unauthorized company is simply absent from the list, so naming it routes nowhere
    assert route_documents("Kroger revenue", ["target_fy2026"]) is None


NB = ["northbridge_fy2025_results", "northbridge_fy2026_pricing_memo", "target_fy2026", "walmart_fy2026"]


def test_our_questions_include_own_documents():
    got = route_documents("How does our operating margin compare to Target's?", NB, own="northbridge")
    assert got == ["northbridge_fy2025_results", "northbridge_fy2026_pricing_memo", "target_fy2026"]
    assert route_documents("What is our gross margin?", NB, own="northbridge") == [
        "northbridge_fy2025_results", "northbridge_fy2026_pricing_memo"]


def test_our_question_for_a_caller_who_cannot_see_own_documents_searches_nothing():
    visible = ["target_fy2026", "walmart_fy2026"]
    assert route_documents("What is our gross margin?", visible, own="northbridge") == []
    assert route_documents("How does our margin compare to Target?", visible, own="northbridge") == ["target_fy2026"]


def test_us_abbreviation_is_not_first_person():
    assert route_documents("What are U.S. net sales?", NB, own="northbridge") is None


def test_target_is_a_company_only_when_capitalised():
    docs = ["target_fy2025", "walmart_fy2026", "northbridge_fy2025_results"]
    assert route_documents("What is our three-year revenue target?", docs, own="northbridge") == ["northbridge_fy2025_results"]
    assert route_documents("What were Target's net sales?", docs) == ["target_fy2025"]
    assert route_documents("How does our margin compare to Target's?", docs, own="northbridge") == [
        "northbridge_fy2025_results", "target_fy2025"]


def test_company_tokens_are_the_words_that_spell_a_routed_company():
    from atlas.routing import company_tokens
    assert company_tokens("What were Home Depot's net sales in fiscal 2025?", ["homedepot_fy2025"]) == {"home", "depot"}
    assert company_tokens("Which had higher revenue, Walmart or Costco?", ["walmart_fy2026", "costco_fy2026"]) == {"walmart", "costco"}
    assert company_tokens("What were Amazon's sales?", ["walmart_fy2026"]) == set()
    assert company_tokens("anything", None) == set()


def test_focused_query_drops_question_words():
    from atlas.routing import focused_query
    q = "Which earned more operating income, Home Depot or Target?"
    assert focused_query(q, ["homedepot_fy2025"], ["homedepot_fy2025", "target_fy2026"]) == "operating income Home Depot"