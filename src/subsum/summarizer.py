"""Parse, expand and summarize IPv4 network lists."""

import ipaddress
from typing import NamedTuple


class ParseResult(NamedTuple):
    """Outcome of parsing input lines.

    ``skipped_lines`` holds ``(line_number, text)`` for lines that are not an
    IPv4 address or network. ``normalized_lines`` holds
    ``(line_number, text, network)`` for entries that had host bits set, such
    as ``10.0.11.5/24``, together with the network they were read as.
    """

    networks: list[ipaddress.IPv4Network]
    skipped_lines: list[tuple[int, str]]
    normalized_lines: list[tuple[int, str, ipaddress.IPv4Network]]


def parse_networks(lines: list[str]) -> ParseResult:
    """Parse one IPv4 address or CIDR network per line.

    Blank lines are ignored. Line numbers start at 1 and match the position
    of each line in ``lines``.
    """
    networks: list[ipaddress.IPv4Network] = []
    skipped_lines: list[tuple[int, str]] = []
    normalized_lines: list[tuple[int, str, ipaddress.IPv4Network]] = []

    for line_number, line in enumerate(lines, start=1):
        text = line.strip()
        if not text:
            continue

        try:
            interface = ipaddress.IPv4Interface(text)
        except ValueError:
            skipped_lines.append((line_number, text))
            continue

        network = interface.network
        if interface.ip != network.network_address:
            normalized_lines.append((line_number, text, network))
        networks.append(network)

    return ParseResult(networks, skipped_lines, normalized_lines)


def summarize_networks(
    networks: list[ipaddress.IPv4Network],
) -> list[ipaddress.IPv4Network]:
    """Merge adjacent and overlapping networks.

    The result covers exactly the same addresses as the input, never more,
    and is sorted.
    """
    return list(ipaddress.collapse_addresses(networks))


def apply_minimum_mask(
    networks: list[ipaddress.IPv4Network], min_mask: int
) -> list[ipaddress.IPv4Network]:
    """Widen every network longer than ``/min_mask`` to ``/min_mask``.

    Unlike summarization, this adds addresses that were not in the input.
    Duplicates are removed and the result is sorted.
    """
    if not 0 <= min_mask <= 32:
        raise ValueError(f"min_mask must be between 0 and 32, got {min_mask}")

    widened = {
        net.supernet(new_prefix=min_mask) if net.prefixlen > min_mask else net
        for net in networks
    }
    return sorted(widened)


def networks_to_strings(networks: list[ipaddress.IPv4Network]) -> list[str]:
    """Format networks in sorted order, writing /32 networks as bare IPs."""
    return [
        str(net.network_address) if net.prefixlen == 32 else str(net)
        for net in sorted(networks)
    ]
