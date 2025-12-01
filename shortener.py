from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from database import get_connection
from logger import logger

BASE62_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
SECRET_KEY_ENV_VAR = "SHORTENER_SECRET_KEY"
SECRET_FILE = Path(__file__).resolve().parent / "data" / "secret.key"
MAX_COLLISION_ATTEMPTS = 100


def _load_secret_key() -> str:
    env_value = os.getenv(SECRET_KEY_ENV_VAR)
    if env_value:
        logger.debug("Loaded secret key from environment variable {env}", env=SECRET_KEY_ENV_VAR)
        return env_value

    if SECRET_FILE.exists():
        stored = SECRET_FILE.read_text(encoding="utf-8").strip()
        if stored:
            logger.debug("Loaded secret key from file {path}", path=str(SECRET_FILE))
            return stored

    SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
    generated = secrets.token_hex(32)
    SECRET_FILE.write_text(generated, encoding="utf-8")
    try:
        os.chmod(SECRET_FILE, 0o600)
    except OSError as exc:
        logger.warning(
            "Failed to tighten permissions on secret key file {path}: {error}",
            path=str(SECRET_FILE),
            error=str(exc),
        )
    logger.info("Generated new secret key at {path}", path=str(SECRET_FILE))
    return generated


SECRET_KEY = _load_secret_key()


def encode_base62(number: int) -> str:
    if number < 0:
        raise ValueError("Number must be non-negative")
    if number == 0:
        return BASE62_ALPHABET[0]

    base = len(BASE62_ALPHABET)
    digits: list[str] = []
    while number:
        number, remainder = divmod(number, base)
        digits.append(BASE62_ALPHABET[remainder])
    return "".join(reversed(digits))


def _generate_secret_code(normalized_url: str, counter: int = 0) -> str:
    message = normalized_url if counter == 0 else f"{normalized_url}|{counter}"
    digest = hmac.new(
        SECRET_KEY.encode("utf-8"),
        msg=message.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    code_int = int.from_bytes(digest[:8], "big", signed=False)
    return encode_base62(code_int)[:10]


def _obtain_unique_code(conn, normalized_url: str) -> str:
    for counter in range(MAX_COLLISION_ATTEMPTS):
        candidate = _generate_secret_code(normalized_url, counter)
        existing = conn.execute(
            "SELECT original_url FROM urls WHERE code = ?",
            (candidate,),
        ).fetchone()
        if not existing:
            logger.debug(
                "Using freshly generated code {code} for URL {url}",
                code=candidate,
                url=normalized_url,
            )
            return candidate
        if existing["original_url"] == normalized_url:
            logger.debug(
                "Reusing stable code {code} for URL {url}",
                code=candidate,
                url=normalized_url,
            )
            return candidate
        logger.warning(
            "Collision detected for code {code}; retrying with counter {counter}",
            code=candidate,
            counter=counter + 1,
        )
    raise RuntimeError("Failed to generate a unique short code")


def normalize_url(raw_url: str) -> str:
    candidate = raw_url.strip()
    if not candidate:
        logger.debug("Received empty URL input")
        raise ValueError("URL can not be empty")

    parsed = urlparse(candidate)
    if not parsed.scheme:
        parsed = urlparse(f"http://{candidate}")

    if parsed.scheme not in {"http", "https"}:
        logger.debug("Unsupported scheme for URL {url}", url=candidate)
        raise ValueError("Only http and https URLs are supported")

    if not parsed.netloc:
        logger.debug("Missing hostname for URL {url}", url=candidate)
        raise ValueError("URL is missing a hostname")

    normalized = parsed.geturl()
    logger.debug("Normalized URL {url}", url=normalized)
    return normalized


def get_or_create_short_code(original_url: str) -> str:
    normalized = normalize_url(original_url)
    timestamp = datetime.utcnow().isoformat(timespec="seconds")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT code FROM urls WHERE original_url = ?",
            (normalized,),
        ).fetchone()
        if row and row["code"]:
            logger.debug(
                "Returning existing code {code} for URL {url}",
                code=row["code"],
                url=normalized,
            )
            return row["code"]

        code = _obtain_unique_code(conn, normalized)
        conn.execute(
            "INSERT INTO urls (code, original_url, created_at) VALUES (?, ?, ?)",
            (code, normalized, timestamp),
        )
        logger.info(
            "Stored new code {code} for URL {url}",
            code=code,
            url=normalized,
        )
        return code


def resolve_code(code: str) -> Optional[str]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT original_url FROM urls WHERE code = ?",
            (code,),
        ).fetchone()
        if not row:
            logger.warning("No URL found for code {code}", code=code)
            return None
        logger.debug("Resolved code {code} to URL {url}", code=code, url=row["original_url"])
        return row["original_url"]


def list_recent_urls(limit: int = 10) -> list[dict[str, str]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT code, original_url, created_at FROM urls ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    logger.debug("Fetched {count} recent URLs", count=len(rows))
    return [dict(row) for row in rows]
