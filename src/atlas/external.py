"""Calls that leave the machine (hosted LLM, hosted embeddings).

Two rules. (1) Off unless the operator opts in: ATLAS_ALLOW_EXTERNAL=1 must be set in the environment, because
these calls send document text (and, for images, page pictures) to a third party, including text from documents
the caller has no part in; a config file alone cannot turn that on. (2) Failures are bounded and quiet: timeouts,
retries with backoff on 408/429/5xx, and an ExternalCallError that never contains response bodies or keys.
"""
from __future__ import annotations

import os
import time
from typing import Callable

import httpx

RETRYABLE = {408, 425, 429, 500, 502, 503, 504}


class ExternalCallError(RuntimeError):
    """A hosted call failed after retries. The message names the failure class only."""


def is_local_url(url: str) -> bool:
    """True for an endpoint on this machine (Ollama and similar): nothing leaves the computer."""
    from urllib.parse import urlparse
    return (urlparse(url).hostname or "") in ("localhost", "127.0.0.1", "::1")


def require_opt_in(what: str) -> None:
    if os.environ.get("ATLAS_ALLOW_EXTERNAL") != "1":
        raise PermissionError(f"{what} sends document content to an external service; set ATLAS_ALLOW_EXTERNAL=1 "
                              "in the environment to allow it")


def post_json(url: str, payload: dict, headers: dict, transport: httpx.BaseTransport | None = None,
              timeout: float = 30.0, retries: int = 2, backoff: float = 1.0,
              sleep: Callable[[float], None] = time.sleep) -> dict:
    last = "unknown error"
    for attempt in range(retries + 1):
        delay = backoff * (2 ** attempt)
        try:
            with httpx.Client(transport=transport, timeout=timeout) as client:
                resp = client.post(url, json=payload, headers=headers)
            if resp.status_code in RETRYABLE:
                last = f"HTTP {resp.status_code}"
                retry_after = resp.headers.get("retry-after", "")
                if retry_after.isdigit():
                    delay = max(delay, min(float(retry_after), 30.0))
                if attempt < retries:
                    sleep(delay)
                    continue
                raise ExternalCallError(last)
            if resp.status_code >= 400:
                raise ExternalCallError(f"HTTP {resp.status_code}")
            return resp.json()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last = type(exc).__name__
            if attempt < retries:
                sleep(delay)
                continue
            raise ExternalCallError(last) from None
        except ValueError:                      # body was not JSON
            raise ExternalCallError("invalid JSON in response") from None
    raise ExternalCallError(last)