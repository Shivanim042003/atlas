FROM python:3.12-slim
RUN useradd -m -u 1000 user && mkdir -p /app && chown user:user /app
USER user
WORKDIR /app
ENV PATH="/home/user/.local/bin:$PATH" PYTHONUTF8=1
COPY --chown=user pyproject.toml README.md ./
COPY --chown=user src ./src
RUN pip install --no-cache-dir . pymupdf
COPY --chown=user configs ./configs
COPY --chown=user scripts ./scripts
COPY --chown=user public_pdfs ./public_pdfs
# The app asks for this opt-in whenever it starts, ingest included (ingest itself makes no model calls).
ENV ATLAS_PRODUCTION=1 ATLAS_ALLOW_EXTERNAL=1 ATLAS_RATE_LIMIT_PER_MIN=20 FORWARDED_ALLOW_IPS=*
# Public SEC filings only. The index is built here, so no private document can be inside the image.
RUN python scripts/import_docs.py public_pdfs --text-layer --out data/deploy/corpus --group public \
 && python -m atlas --config configs/deploy.toml ingest
COPY --chown=user start.py ./
EXPOSE 7860
CMD ["python", "start.py"]