# Atlas Phase 1 slice. Everything runs locally; no network or paid service needed.
export PYTHONPATH := src
PY ?= python3
CONFIG ?= configs/slice.toml
RUN ?= artifacts/final

.PHONY: scale-eval scale-noisy install corpus ingest demo-local eval-retrieval eval-answers eval-all report test clean

install:
	$(PY) -m pip install --break-system-packages -e ".[dev]"   # also needs the tesseract binary on PATH

corpus:
	$(PY) -m atlas --config $(CONFIG) gen-corpus

ingest: corpus
	$(PY) -m atlas --config $(CONFIG) ingest

# One command: build the 20-document corpus, OCR + index it, serve the viewer at http://127.0.0.1:8000
demo-local: ingest
	$(PY) -m atlas --config $(CONFIG) serve

eval-retrieval: ingest
	$(PY) -m atlas --config $(CONFIG) eval --tracks retrieval --out $(RUN)-retrieval

# Full evaluation: retrieval ablations, answers, access control. Writes metrics.json, per_question.jsonl, report.md
eval-answers: ingest
	$(PY) -m atlas --config $(CONFIG) eval --out $(RUN)

eval-all: eval-answers

report:
	$(PY) -m atlas --config $(CONFIG) report --run $(RUN)

test:
	$(PY) -m pytest -q

clean:
	$(PY) -m atlas --config $(CONFIG) clean

# Phase 2: 400-document corpus. Each target builds its own corpus/state under data/scale*/ and writes artifacts/scale*/.
scale-eval:
	$(MAKE) eval-answers CONFIG=configs/scale.toml RUN=artifacts/scale/baseline

scale-noisy:
	$(MAKE) eval-answers CONFIG=configs/scale_noisy.toml RUN=artifacts/scale_noisy/baseline

# Phase 3: layout chunking, parent expansion, reranker, RRF tuning (writes artifacts/scale/ablations/)
ablate:
	$(PY) -m atlas --config configs/scale.toml gen-corpus
	$(PY) -m atlas --config configs/scale.toml ablate

# Phase 4: pixel-only questions, A/B/C matrix (row C needs torch + transformers + a model download; skipped otherwise)
matrix:
	$(PY) -m atlas --config configs/scale_visual.toml gen-corpus
	$(PY) -m atlas --config configs/scale_visual.toml matrix

# Learned text encoder on the 400-document corpus (needs: pip install fastembed)
bge:
	$(PY) -m atlas --config configs/scale_bge.toml gen-corpus
	$(PY) -m atlas --config configs/scale_bge.toml ingest
	$(PY) -m atlas --config configs/scale_bge.toml eval --out artifacts/scale_bge/baseline