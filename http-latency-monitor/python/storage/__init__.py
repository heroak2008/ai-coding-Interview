"""Input adapters for the HTTP latency monitor."""

from .jsonl_loader import LoadResult, load_jsonl

__all__ = ["LoadResult", "load_jsonl"]
