from pathlib import Path

from atlas.config import load_config

ROOT = Path(__file__).resolve().parents[1]


def test_finance_configs_parse():
    llm = load_config(ROOT / "configs" / "finance_llm.toml")
    assert load_config(ROOT / "configs" / "finance.toml").retrieval.evidence_pages == 3
    assert llm.answer.backend == "llm_grounded"
    assert llm.retrieval.synonyms and llm.retrieval.per_company
    assert llm.retrieval.evidence_pages == 4 and llm.retrieval.max_evidence == 8    # run_llm_v11.ps1 -EvidencePages changes these per run