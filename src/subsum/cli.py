import argparse
import sys
from pathlib import Path

from .summarizer import parse_networks, summarize_networks, networks_to_strings


def get_output_path(input_path: Path, output_path: Path | None) -> Path:
    if output_path is not None:
        return output_path
    return input_path.parent / f"{input_path.stem}_out{input_path.suffix}"


def sort_file(input_path: Path) -> int:
    try:
        content = input_path.read_text()
    except FileNotFoundError:
        print(f"Error: File '{input_path}' not found", file=sys.stderr)
        return 1
    except IOError as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        return 1

    lines = content.strip().split("\n")
    result = parse_networks(lines)

    if not result.networks:
        print("Error: No valid network entries found in file", file=sys.stderr)
        return 1

    for line_num, invalid_line in result.skipped_lines:
        print(
            f"Warning: Skipping invalid line {line_num}: '{invalid_line}'",
            file=sys.stderr,
        )

    sorted_networks = sorted(
        result.networks, key=lambda n: (n.network_address, n.prefixlen)
    )

    try:
        input_path.write_text("\n".join(networks_to_strings(sorted_networks)) + "\n")
    except IOError as e:
        print(f"Error writing file: {e}", file=sys.stderr)
        return 1

    print(f"Sorted {len(sorted_networks)} networks in '{input_path}'")
    return 0


def summarize_file(input_path: Path, output_path: Path | None) -> int:
    try:
        content = input_path.read_text()
    except FileNotFoundError:
        print(f"Error: File '{input_path}' not found", file=sys.stderr)
        return 1
    except IOError as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        return 1

    lines = content.strip().split("\n")
    result = parse_networks(lines)

    if not result.networks:
        print("Error: No valid network entries found in file", file=sys.stderr)
        return 1

    for line_num, invalid_line in result.skipped_lines:
        print(
            f"Warning: Skipping invalid line {line_num}: '{invalid_line}'",
            file=sys.stderr,
        )

    input_count = len(result.networks)
    summarized = summarize_networks(result.networks)
    output_count = len(summarized)

    out_path = get_output_path(input_path, output_path)

    try:
        out_path.write_text("\n".join(networks_to_strings(summarized)) + "\n")
    except IOError as e:
        print(f"Error writing file: {e}", file=sys.stderr)
        return 1

    compression = (
        f"({input_count - output_count} removed, {(1 - output_count / input_count) * 100:.1f}% reduction)"
        if input_count > 0
        else ""
    )
    print(
        f"Input: {input_count} networks -> Output: {output_count} networks {compression}"
    )
    print(f"Output written to: {out_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="subsum", description="Summarize network lists for routing"
    )
    parser.add_argument("input_file", type=Path, help="Input file with network list")
    parser.add_argument(
        "-s",
        "--sort",
        action="store_true",
        help="Sort networks in place instead of summarizing",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file path (default: <input>_out.<ext>)",
    )

    args = parser.parse_args(argv)

    if args.sort:
        if args.output:
            print("Error: --output cannot be used with --sort", file=sys.stderr)
            return 1
        return sort_file(args.input_file)

    return summarize_file(args.input_file, args.output)
