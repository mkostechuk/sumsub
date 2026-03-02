import ipaddress
import pytest

from subsum import summarize_networks, parse_networks, networks_to_strings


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
    assert len(result.skipped_lines) == 3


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
