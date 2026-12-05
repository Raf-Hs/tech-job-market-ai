"""HTTP client with retries, rate-limit awareness and cached bulk downloads.

All network access in the project goes through this module so that retry,
timeout, user-agent and caching behavior are consistent and testable.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from tech_jobs.config import get_settings
from tech_jobs.logging_utils import get_logger

LOG = get_logger(__name__)
RETRY_STATUS = {408, 425, 429, 500, 502, 503, 504}


@dataclass
class DownloadResult:
    url: str
    path: Path
    bytes: int
    sha256: str
    cached: bool
    last_modified: str | None = None
    etag: str | None = None


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


def _state_path() -> Path:
    settings = get_settings()
    settings.raw_dir.mkdir(parents=True, exist_ok=True)
    return settings.raw_dir / ".download_state.json"


def _read_state() -> dict[str, Any]:
    path = _state_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _write_state(state: dict[str, Any]) -> None:
    path = _state_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


class HttpClient:
    def __init__(
        self,
        user_agent: str | None = None,
        timeout: int | None = None,
        max_retries: int | None = None,
        backoff: float | None = None,
    ) -> None:
        settings = get_settings()
        self.user_agent = user_agent or settings.user_agent
        self.timeout = timeout or settings.request_timeout_seconds
        self.max_retries = max_retries if max_retries is not None else settings.max_retries
        self.backoff = backoff if backoff is not None else settings.backoff_seconds
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": self.user_agent,
                "Accept": "application/json, text/plain, text/html, application/octet-stream, */*",
            }
        )
        retry = Retry(
            total=self.max_retries,
            backoff_factor=0.5,
            status_forcelist=sorted(RETRY_STATUS),
            allowed_methods=frozenset({"GET", "HEAD", "POST", "OPTIONS"}),
            raise_on_status=False,
            respect_retry_after_header=True,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self._last_request: dict[str, float] = {}

    def _throttle(self, url: str, min_interval: float = 0.0) -> None:
        host = urlparse(url).netloc
        last = self._last_request.get(host, 0.0)
        wait = min_interval - (time.monotonic() - last)
        if wait > 0:
            time.sleep(wait)
        self._last_request[host] = time.monotonic()

    def _request(self, method: str, url: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        last_exc: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                self._throttle(url, kwargs.pop("min_interval", 0.0))
                resp = self.session.request(method, url, **kwargs)
                if resp.status_code in RETRY_STATUS:
                    wait = self._retry_wait(resp, attempt)
                    LOG.warning(
                        "HTTP %s %s on %s (attempt %s/%s); sleeping %.1fs",
                        resp.status_code,
                        method,
                        url,
                        attempt,
                        self.max_retries,
                        wait,
                    )
                    if attempt < self.max_retries:
                        time.sleep(wait)
                        continue
                return resp
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_exc = exc
                wait = self._retry_wait(None, attempt)
                LOG.warning(
                    "Network error on %s (attempt %s/%s): %s; sleeping %.1fs",
                    url,
                    attempt,
                    self.max_retries,
                    exc,
                    wait,
                )
                if attempt < self.max_retries:
                    time.sleep(wait)
        if last_exc:
            raise last_exc
        raise RuntimeError(f"Request failed after {self.max_retries} attempts: {url}")

    def _retry_wait(self, resp: requests.Response | None, attempt: int) -> float:
        if resp is not None:
            retry_after = resp.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                return min(float(retry_after), 60.0)
        base = self.backoff * (2 ** (attempt - 1))
        return min(base + random.uniform(0, 1), 60.0)

    def get(self, url: str, **kwargs: Any) -> requests.Response:
        return self._request("GET", url, **kwargs)

    def head(self, url: str, **kwargs: Any) -> requests.Response:
        return self._request("HEAD", url, **kwargs)

    def get_json(self, url: str, **kwargs: Any) -> Any:
        resp = self.get(url, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def get_text(self, url: str, **kwargs: Any) -> str:
        resp = self.get(url, **kwargs)
        resp.raise_for_status()
        if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
            resp.encoding = resp.apparent_encoding or "utf-8"
        return resp.text

    def post_json(self, url: str, payload: dict[str, Any], **kwargs: Any) -> Any:
        resp = self._request("POST", url, json=payload, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def download(
        self,
        url: str,
        dest: Path,
        *,
        force: bool = False,
        use_cache: bool = True,
        expected_sha256: str | None = None,
        min_interval: float = 0.0,
        max_age_hours: float | None = None,
    ) -> DownloadResult:
        """Download a URL to ``dest`` atomically, reusing an unchanged cached file.

        Cache validation uses a HEAD request when available. For large, slow
        bulk files, ``max_age_hours`` allows reuse of a recent verified file
        without another network round-trip. Pass ``force=True`` to bypass.
        """
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        state = _read_state()
        entry = state.get(url, {})
        if dest.exists() and use_cache and not force:
            if expected_sha256:
                cached_hash = sha256_file(dest)
                if cached_hash == expected_sha256:
                    return DownloadResult(url, dest, dest.stat().st_size, cached_hash, True,
                                          entry.get("last_modified"), entry.get("etag"))
            elif entry.get("sha256") and entry.get("bytes") == dest.stat().st_size:
                if max_age_hours is not None:
                    age_hours = (time.time() - dest.stat().st_mtime) / 3600.0
                    if age_hours <= max_age_hours:
                        return DownloadResult(url, dest, dest.stat().st_size, entry["sha256"], True,
                                              entry.get("last_modified"), entry.get("etag"))
                try:
                    head = self.head(url, min_interval=min_interval)
                    if head.status_code < 400:
                        remote_len = head.headers.get("Content-Length")
                        remote_lm = head.headers.get("Last-Modified")
                        remote_etag = head.headers.get("ETag")
                        same = (
                            (not remote_len or int(remote_len) == dest.stat().st_size)
                            and (not remote_lm or remote_lm == entry.get("last_modified"))
                            and (not remote_etag or remote_etag == entry.get("etag"))
                        )
                        if same:
                            return DownloadResult(url, dest, dest.stat().st_size, entry["sha256"], True,
                                                  remote_lm, remote_etag)
                except Exception as exc:  # HEAD is an optimization, not a requirement
                    LOG.debug("HEAD validation failed for %s: %s", url, exc)

        LOG.info("Downloading %s -> %s", url, dest)
        tmp = dest.with_name(dest.name + ".part")
        h = hashlib.sha256()
        total = 0
        try:
            with self.get(url, stream=True, min_interval=min_interval) as resp:
                resp.raise_for_status()
                with tmp.open("wb") as fh:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        if not chunk:
                            continue
                        fh.write(chunk)
                        h.update(chunk)
                        total += len(chunk)
            digest = h.hexdigest()
            if expected_sha256 and digest != expected_sha256:
                raise ValueError(
                    f"Checksum mismatch for {url}: expected {expected_sha256}, got {digest}"
                )
            os.replace(tmp, dest)
        except Exception:
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            raise
        state[url] = {
            "sha256": digest,
            "bytes": total,
            "last_modified": resp.headers.get("Last-Modified"),
            "etag": resp.headers.get("ETag"),
            "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        _write_state(state)
        return DownloadResult(url, dest, total, digest, False,
                              resp.headers.get("Last-Modified"), resp.headers.get("ETag"))

    def save_raw_json(self, payload: Any, dest: Path) -> Path:
        """Persist a raw API payload for audit without committing it to Git."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=None), encoding="utf-8")
        os.replace(tmp, dest)
        return dest


def result_dict(result: DownloadResult) -> dict[str, Any]:
    d = asdict(result)
    d["path"] = str(result.path)
    return d
