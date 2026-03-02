import ipaddress
from typing import NamedTuple


class ParseResult(NamedTuple):
    networks: list[ipaddress.IPv4Network]
    skipped_lines: list[tuple[int, str]]


def parse_networks(lines: list[str]) -> ParseResult:
    networks: list[ipaddress.IPv4Network] = []
    skipped_lines: list[tuple[int, str]] = []

    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            skipped_lines.append((i, "<empty line>"))
            continue

        try:
            if "/" in stripped:
                networks.append(ipaddress.IPv4Network(stripped, strict=False))
            else:
                networks.append(ipaddress.IPv4Network(stripped, strict=False))
        except ValueError:
            skipped_lines.append((i, stripped))

    return ParseResult(networks=networks, skipped_lines=skipped_lines)


def remove_subnets(
    networks: list[ipaddress.IPv4Network],
) -> list[ipaddress.IPv4Network]:
    if not networks:
        return []

    networks_set = set(networks)
    result: list[ipaddress.IPv4Network] = []

    for net in networks:
        is_subnet = False
        for other in networks_set:
            if net != other and net.subnet_of(other):
                is_subnet = True
                break

        if not is_subnet:
            result.append(net)

    return result


def can_merge(
    net1: ipaddress.IPv4Network,
    net2: ipaddress.IPv4Network,
    all_networks: set[ipaddress.IPv4Network],
) -> ipaddress.IPv4Network | None:
    if net1.prefixlen != net2.prefixlen:
        return None

    try:
        supernet = net1.supernet()
    except ValueError:
        return None

    if supernet != net2.supernet():
        return None

    if net1 > net2:
        net1, net2 = net2, net1

    if net1.network_address + net1.num_addresses != net2.network_address:
        return None

    for subnet in supernet.subnets(new_prefix=net1.prefixlen):
        if subnet not in all_networks:
            return None

    return supernet


def summarize_networks(
    networks: list[ipaddress.IPv4Network],
) -> list[ipaddress.IPv4Network]:
    if not networks:
        return []

    networks = remove_subnets(networks)

    networks_set: set[ipaddress.IPv4Network] = set(networks)

    changed = True
    while changed:
        changed = False
        networks.sort(key=lambda n: (n.network_address, n.prefixlen))

        i = 0
        new_networks: list[ipaddress.IPv4Network] = []

        while i < len(networks):
            if i + 1 < len(networks):
                merged = can_merge(networks[i], networks[i + 1], networks_set)
                if merged is not None:
                    new_networks.append(merged)
                    networks_set.discard(networks[i])
                    networks_set.discard(networks[i + 1])
                    networks_set.add(merged)
                    i += 2
                    changed = True
                    continue

            new_networks.append(networks[i])
            i += 1

        networks = new_networks

    networks.sort(key=lambda n: (n.network_address, n.prefixlen))
    return networks


def networks_to_strings(networks: list[ipaddress.IPv4Network]) -> list[str]:
    return [
        str(n) for n in sorted(networks, key=lambda n: (n.network_address, n.prefixlen))
    ]
