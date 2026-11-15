import ipaddress
import itertools
import random

import pytest

from subsum import (
    apply_minimum_mask,
    networks_to_strings,
    parse_networks,
    summarize_networks,
)


def networks_from_strings(strings: list[str]) -> list[ipaddress.IPv4Network]:
    return [ipaddress.IPv4Network(s, strict=False) for s in strings]


def test_first_case():
    input_networks = networks_from_strings(
        [
            "10.0.10.0/24",
            "10.0.11.0/24",
        ]
    )

    result = summarize_networks(input_networks)
    result_str = networks_to_strings(result)

    assert result_str == ["10.0.10.0/23"]


def test_second_case():
    input_networks = networks_from_strings(
        [
            "172.16.0.0/16",
            "172.16.100.100",
        ]
    )

    result = summarize_networks(input_networks)
    result_str = networks_to_strings(result)

    assert result_str == ["172.16.0.0/16"]


def test_third_case():
    input_networks = networks_from_strings(
        [
            "192.168.3.0/24",
            "192.168.4.0/24",
            "192.168.4.2/32",
            "192.168.1.0/24",
            "192.168.5.0/24",
        ]
    )

    result = summarize_networks(input_networks)
    result_str = networks_to_strings(result)

    assert result_str == [
        "192.168.1.0/24",
        "192.168.3.0/24",
        "192.168.4.0/23",
    ]


def test_fourth_case():
    input_networks = networks_from_strings(
        [
            "34.0.0.0/10",
            "34.64.0.0/10",
            "34.128.0.0/10",
            "35.192.0.0/14",
            "35.196.0.0/15",
            "35.198.0.0/16",
            "35.199.0.0/17",
            "35.199.128.0/18",
            "35.200.0.0/13",
            "35.208.0.0/12",
        ]
    )

    result = summarize_networks(input_networks)
    result_str = networks_to_strings(result)

    assert result_str == [
        "34.0.0.0/9",
        "34.128.0.0/10",
        "35.192.0.0/14",
        "35.196.0.0/15",
        "35.198.0.0/16",
        "35.199.0.0/17",
        "35.199.128.0/18",
        "35.200.0.0/13",
        "35.208.0.0/12",
    ]


def test_parse_networks_valid():
    lines = ["10.0.0.0/24", "192.168.1.1", "172.16.0.0/16"]
    result = parse_networks(lines)

    assert len(result.networks) == 3
    assert len(result.skipped_lines) == 0


def test_parse_networks_with_invalid():
    lines = ["10.0.0.0/24", "invalid", "", "192.168.1.1", "not.an.ip"]
    result = parse_networks(lines)

    assert len(result.networks) == 2
    assert result.skipped_lines == [(2, "invalid"), (5, "not.an.ip")]


def test_parse_networks_ignores_blank_lines():
    result = parse_networks(["", "   ", "10.0.0.0/24", "	"])

    assert networks_to_strings(result.networks) == ["10.0.0.0/24"]
    assert result.skipped_lines == []


def test_parse_networks_host_bits_are_normalized():
    result = parse_networks(["10.0.11.5/24", "10.0.12.0/24", "10.0.13.7"])

    assert networks_to_strings(result.networks) == [
        "10.0.11.0/24",
        "10.0.12.0/24",
        "10.0.13.7",
    ]
    assert result.normalized_lines == [
        (1, "10.0.11.5/24", ipaddress.IPv4Network("10.0.11.0/24"))
    ]


def test_parse_networks_accepts_netmask_notation():
    result = parse_networks(["10.0.0.0/255.255.255.0"])

    assert networks_to_strings(result.networks) == ["10.0.0.0/24"]


@pytest.mark.parametrize(
    "line", ["2001:db8::/32", "10.0.0.0/33", "10.0.0", "010.0.0.1", "# comment"]
)
def test_parse_networks_rejects_non_ipv4(line: str):
    result = parse_networks([line])

    assert result.networks == []
    assert result.skipped_lines == [(1, line)]


def test_empty_input():
    result = summarize_networks([])
    assert result == []


def test_single_network():
    input_networks = networks_from_strings(["10.0.0.0/24"])
    result = summarize_networks(input_networks)
    assert networks_to_strings(result) == ["10.0.0.0/24"]


def test_non_adjacent_networks():
    input_networks = networks_from_strings(
        [
            "10.0.0.0/24",
            "10.0.2.0/24",
        ]
    )

    result = summarize_networks(input_networks)
    result_str = networks_to_strings(result)

    assert result_str == ["10.0.0.0/24", "10.0.2.0/24"]


def test_minimum_mask_expansion():
    input_networks = networks_from_strings(
        [
            "192.168.100.128/25",
            "192.168.101.30",
            "192.168.106.0/23",
        ]
    )

    result = apply_minimum_mask(input_networks, 24)
    result_str = networks_to_strings(result)

    assert result_str == [
        "192.168.100.0/24",
        "192.168.101.0/24",
        "192.168.106.0/23",
    ]


def test_minimum_mask_preserves_larger():
    input_networks = networks_from_strings(
        [
            "10.0.0.0/16",
            "10.1.0.0/16",
            "10.2.0.0/24",
        ]
    )

    result = apply_minimum_mask(input_networks, 20)
    result_str = networks_to_strings(result)

    assert result_str == [
        "10.0.0.0/16",
        "10.1.0.0/16",
        "10.2.0.0/20",
    ]


def test_minimum_mask_with_summarization():
    input_networks = networks_from_strings(
        [
            "192.168.100.128/25",
            "192.168.101.30",
            "192.168.106.0/23",
        ]
    )

    expanded = apply_minimum_mask(input_networks, 24)
    result = summarize_networks(expanded)
    result_str = networks_to_strings(result)

    assert result_str == [
        "192.168.100.0/23",
        "192.168.106.0/23",
    ]


def test_minimum_mask_32_no_effect():
    input_networks = networks_from_strings(
        [
            "192.168.1.0/24",
            "192.168.2.0/23",
            "10.0.0.1",
        ]
    )

    result = apply_minimum_mask(input_networks, 32)
    result_str = networks_to_strings(result)

    assert result_str == [
        "10.0.0.1",
        "192.168.1.0/24",
        "192.168.2.0/23",
    ]


def test_minimum_mask_0_expands_all():
    input_networks = networks_from_strings(
        [
            "192.168.1.0/24",
            "10.0.0.1",
        ]
    )

    result = apply_minimum_mask(input_networks, 0)
    result_str = networks_to_strings(result)

    assert result_str == ["0.0.0.0/0"]


def test_minimum_mask_invalid():
    with pytest.raises(ValueError):
        apply_minimum_mask([], -1)

    with pytest.raises(ValueError):
        apply_minimum_mask([], 33)


def test_minimum_mask_deduplicates_expanded_networks():
    input_networks = networks_from_strings(
        [
            "192.168.1.1",
            "192.168.1.2",
            "192.168.1.100",
            "192.168.1.255",
        ]
    )

    result = apply_minimum_mask(input_networks, 24)
    result_str = networks_to_strings(result)

    assert result_str == ["192.168.1.0/24"]


def test_minimum_mask_with_summarization_real_world():
    input_networks = networks_from_strings(
        [
            "188.114.96.0",
            "188.114.96.1",
            "188.114.96.10",
            "188.114.96.12",
            "188.114.97.0",
            "188.114.97.1",
            "188.114.97.10",
            "188.114.97.12",
        ]
    )

    expanded = apply_minimum_mask(input_networks, 24)
    result = summarize_networks(expanded)
    result_str = networks_to_strings(result)

    assert result_str == ["188.114.96.0/23"]


def test_minimum_mask_adjacent_expanded_then_merged():
    input_networks = networks_from_strings(
        [
            "10.0.0.1",
            "10.0.0.50",
            "10.0.1.1",
            "10.0.1.50",
        ]
    )

    expanded = apply_minimum_mask(input_networks, 24)
    result = summarize_networks(expanded)
    result_str = networks_to_strings(result)

    assert result_str == ["10.0.0.0/23"]


def test_summarize_networks_deduplicates_input():
    input_networks = networks_from_strings(
        [
            "10.0.0.0/24",
            "10.0.0.0/24",
            "10.0.0.0/24",
            "192.168.1.0/24",
            "192.168.1.0/24",
        ]
    )

    result = summarize_networks(input_networks)
    result_str = networks_to_strings(result)

    assert result_str == ["10.0.0.0/24", "192.168.1.0/24"]


def test_networks_to_strings_writes_host_routes_as_bare_ips():
    input_networks = networks_from_strings(["10.0.0.1/32", "10.0.0.0/31", "9.9.9.9"])

    assert networks_to_strings(input_networks) == ["9.9.9.9", "10.0.0.0/31", "10.0.0.1"]


def covered_addresses(networks: list[ipaddress.IPv4Network]) -> set[int]:
    return {int(address) for network in networks for address in network}


def test_summarize_covers_exactly_the_input_addresses():
    """Random check: no address is added or lost, and nothing is left to merge."""
    rng = random.Random(42)
    for _ in range(300):
        input_networks = [
            ipaddress.IPv4Network(
                (0x0A000000 + rng.randrange(512), rng.randint(23, 32)), strict=False
            )
            for _ in range(rng.randint(1, 25))
        ]

        result = summarize_networks(input_networks)

        assert covered_addresses(result) == covered_addresses(input_networks)
        assert result == sorted(set(result))
        for first, second in itertools.pairwise(result):
            assert not first.overlaps(second)
            assert not (
                first.prefixlen == second.prefixlen
                and first.supernet() == second.supernet()
            )
