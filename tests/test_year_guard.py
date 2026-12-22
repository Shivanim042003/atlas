from atlas.answer import years_missing


class Store:
    def __init__(self, pages):
        self.pages = pages

    def lines_for_page(self, doc, page):
        return [{"text": t} for t in self.pages[(doc, page)]]


def test_a_year_missing_from_the_cited_page_is_reported():
    store = Store({("kroger", 54): ["Total sales $ 147,642 $ 147,123 $ 150,039", "2025 2024 2023"]})
    cit = [{"doc_id": "kroger", "page": 54}]
    assert years_missing("What was Kroger's revenue in fiscal 2015?", cit, store) == ["2015"]
    assert years_missing("What were Kroger's total sales in fiscal 2025?", cit, store) == []
    assert years_missing("What were Kroger's total sales?", cit, store) == []