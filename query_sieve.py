#!/usr/bin/env python3
"""Remove explicitly selected query parameter names from HTTP(S) URLs."""

from __future__ import annotations

import argparse
import sys
from urllib.parse import unquote_plus, urlsplit, urlunsplit


def _decoded_name(raw_name: str) -> str | None:
    """Decode a query key for matching; leave undecodable keys untouched."""
    try:
        return unquote_plus(raw_name, encoding="utf-8", errors="strict")
    except UnicodeDecodeError:
        return None


def clean_url(url: str, names: set[str], *, ignore_case: bool = False) -> str:
    """Remove query fields whose decoded key is in *names*.

    The URL must be an absolute HTTP(S) URL with a hostname. Retained query
    fields are kept in their original spelling and order; only matching fields
    are removed. This function never makes a network request.
    """
    if not url or url != url.strip() or any(ch.isspace() for ch in url):
        raise ValueError("URL must be non-empty and contain no whitespace")
    try:
        parts = urlsplit(url)
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            raise ValueError("expected an absolute HTTP(S) URL with a hostname")
        # Accessing .port validates malformed ports and bracketed host syntax.
        _ = parts.port
    except ValueError as exc:
        raise ValueError(f"invalid URL: {exc}") from exc

    if not names:
        return url

    if ignore_case:
        targets = {name.casefold() for name in names}
    else:
        targets = names

    # Split raw fields rather than parse/re-encode them: this preserves retained
    # escapes, duplicate keys, blank values, ordering, and unusual separators.
    kept: list[str] = []
    if parts.query:
        for field in parts.query.split("&"):
            raw_name = field.partition("=")[0]
            decoded = _decoded_name(raw_name)
            candidate = decoded.casefold() if ignore_case and decoded is not None else decoded
            if candidate not in targets:
                kept.append(field)

    query = "&".join(kept)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Remove only query parameter names you specify from HTTP(S) URLs. "
            "No network access; retained fields are not rewritten."
        )
    )
    parser.add_argument(
        "--remove", action="append", required=True, metavar="NAME",
        help="query parameter name to remove (repeat for multiple names)",
    )
    parser.add_argument(
        "--ignore-case", action="store_true",
        help="match decoded parameter names case-insensitively (default: exact case)",
    )
    parser.add_argument("url", nargs="*", help="one or more absolute HTTP(S) URLs; otherwise read lines from stdin")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    urls = args.url
    if not urls:
        if sys.stdin.isatty():
            parser.error("provide URL arguments or pipe URL lines on stdin")
        urls = [line for line in sys.stdin.read().splitlines() if line]
        if not urls:
            parser.error("no URLs were provided")

    try:
        cleaned = [clean_url(url, set(args.remove), ignore_case=args.ignore_case) for url in urls]
    except ValueError as exc:
        print(f"query-sieve: {exc}", file=sys.stderr)
        return 2

    for result in cleaned:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
