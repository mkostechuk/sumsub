"""Summarize IPv4 network lists for routing."""

from .summarizer import (
    ParseResult,
    apply_minimum_mask,
    networks_to_strings,
    parse_networks,
    summarize_networks,
)

__all__ = [
    "ParseResult",
    "apply_minimum_mask",
    "networks_to_strings",
    "parse_networks",
    "summarize_networks",
]
