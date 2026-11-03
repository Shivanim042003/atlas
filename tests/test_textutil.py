from atlas.textutil import anls, exact_match, iou, levenshtein, normalize_answer, tokenize


def test_levenshtein():
    assert levenshtein("kitten", "sitting") == 3
    assert levenshtein("", "abc") == 3


def test_anls_thresholding():
    assert anls("$1,842.34", ["$1,842.34"], 0.5) == 1.0
    assert anls("completely different", ["$1,842.34"], 0.5) == 0.0
    near = anls("Elmstead Grup", ["Elmstead Group"], 0.5)
    assert 0.5 < near < 1.0


def test_anls_takes_best_gold():
    assert anls("b", ["a", "b"], 0.5) == 1.0


def test_exact_match_normalizes_case_and_spacing():
    assert exact_match("  ELMSTEAD   group ", ["Elmstead Group"])
    assert normalize_answer("A  B") == "a b"


def test_tokenize_keeps_ids_and_numbers():
    toks = tokenize("Invoice INV-1234 totals $1,842.34")
    assert "inv-1234" in toks and "1,842.34" in toks


def test_iou():
    assert iou([0, 0, 1, 1], [0, 0, 1, 1]) == 1.0
    assert iou([0, 0, 0.5, 0.5], [0.5, 0.5, 1, 1]) == 0.0
