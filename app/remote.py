"""Fetch JSON from REMOTE_URL with httpx, a timeout and bounded retries."""

import json
import logging
import time
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

BACKOFF_SECONDS: float = 0.5


class RemoteFetchError(Exception):
    """Raised when the remote JSON cannot be fetched or parsed."""


def fetch_json(
    url: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    backoff: float = BACKOFF_SECONDS,
    transport: httpx.BaseTransport | None = None,
) -> Any:
    """GET url and return its parsed JSON.

    Network errors, timeouts and 5xx responses are retried up to max_retries times,
    waiting backoff * attempt seconds between tries. 4xx responses and invalid JSON
    fail at once. Settings default to REMOTE_URL, REQUEST_TIMEOUT and MAX_RETRIES.
    """
    settings = get_settings()
    url = url or settings.remote_url
    timeout = timeout if timeout is not None else settings.request_timeout
    max_retries = max_retries if max_retries is not None else settings.max_retries
    if not url:
        raise RemoteFetchError("REMOTE_URL is not set")

    attempts = max_retries + 1
    last_error = ""
    with httpx.Client(timeout=timeout, transport=transport) as client:
        for attempt in range(1, attempts + 1):
            try:
                response = client.get(url)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                last_error = f"HTTP {status} {exc.response.reason_phrase}"
                if status < 500:
                    raise RemoteFetchError(f"Fetch failed for {url}: {last_error}") from exc
            except httpx.TimeoutException:
                last_error = f"timed out after {timeout}s"
            except httpx.HTTPError as exc:
                last_error = f"{type(exc).__name__}: {exc}"
            except json.JSONDecodeError as exc:
                raise RemoteFetchError(f"Fetch failed for {url}: response is not valid JSON ({exc.msg})") from exc
            logger.warning("Attempt %d/%d for %s failed: %s", attempt, attempts, url, last_error)
            if attempt < attempts:
                time.sleep(backoff * attempt)
    raise RemoteFetchError(f"Fetch failed for {url} after {attempts} attempt(s): {last_error}")


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    target = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        data = fetch_json(target)
    except RemoteFetchError as error:
        logger.error("%s", error)
        sys.exit(1)
    count = len(data) if isinstance(data, list) else 1
    logger.info("Fetched %d item(s); first: %s", count, json.dumps(data[0] if isinstance(data, list) and data else data)[:200])
