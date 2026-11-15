"""Command-line interface for subsum.

All messages, including errors and warnings, are printed to stdout.
"""

import argparse
import codecs
import sys
from dataclasses import dataclass
from pathlib import Path

from .summarizer import (
    ParseResult,
    apply_minimum_mask,
    networks_to_strings,
    parse_networks,
    summarize_networks,
)

# Byte-order marks we recognise, and the codec that reads and writes them.
_BOM_ENCODINGS: tuple[tuple[bytes, str], ...] = (
    (codecs.BOM_UTF8, "utf-8-sig"),
    (codecs.BOM_UTF16_LE, "utf-16"),
    (codecs.BOM_UTF16_BE, "utf-16"),
)


class CliError(Exception):
    """A problem reported to the user as an error message (exit code 1)."""


@dataclass(frozen=True)
class TextFile:
    """Lines of a text file, plus the encoding and line ending it used."""

    lines: list[str]
    encoding: str
    newline: str


def read_text_file(path: Path) -> TextFile:
    """Read a UTF-8 (with or without BOM) or UTF-16 (with BOM) file.

    Bytes that cannot be decoded are replaced, so a damaged line is reported
    as invalid instead of stopping the program.
    """
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        raise CliError(f"File '{path}' not found") from None
    except OSError as e:
        raise CliError(f"Cannot read '{path}': {e.strerror or e}") from None

    encoding = next(
        (name for bom, name in _BOM_ENCODINGS if data.startswith(bom)), "utf-8"
    )
    text = data.decode(encoding, errors="replace")
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return TextFile(lines, encoding, newline)


def write_text_file(path: Path, lines: list[str], like: TextFile) -> None:
    """Write lines using the encoding and line ending of ``like``."""
    text = "".join(line + like.newline for line in lines)
    try:
        path.write_bytes(text.encode(like.encoding))
    except OSError as e:
        raise CliError(f"Cannot write '{path}': {e.strerror or e}") from None


def get_output_path(input_path: Path, output_path: Path | None) -> Path:
    """Return ``output_path``, or ``<input stem>_out<input suffix>`` by default."""
    if output_path is not None:
        return output_path
    return input_path.parent / f"{input_path.stem}_out{input_path.suffix}"


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def load_networks(path: Path, invalid_action: str) -> tuple[ParseResult, TextFile]:
    """Read and parse ``path``, printing a warning for each problem line.

    ``invalid_action`` is the verb used in warnings about invalid lines,
    such as "Skipping" or "Removing".
    """
    source = read_text_file(path)
    result = parse_networks(source.lines)

    warnings = [
        (line_number, f"{invalid_action} invalid line {line_number}: '{text}'")
        for line_number, text in result.skipped_lines
    ]
    warnings += [
        (
            line_number,
            f"Line {line_number}: '{text}' has host bits set, using {network}",
        )
        for line_number, text, network in result.normalized_lines
    ]
    for _, message in sorted(warnings):
        print(f"Warning: {message}")

    if not result.networks:
        if not any(line.strip() for line in source.lines):
            raise CliError(f"Input file '{path}' is empty")
        raise CliError(f"No valid network entries found in '{path}'")

    return result, source


def sort_file(path: Path) -> None:
    """Sort the networks in ``path`` in place, removing invalid lines."""
    result, source = load_networks(path, "Removing")
    write_text_file(path, networks_to_strings(result.networks), source)

    message = f"Sorted {_plural(len(result.networks), 'network')} in '{path}'"
    if result.skipped_lines:
        message += f" ({_plural(len(result.skipped_lines), 'invalid line')} removed)"
    print(message)


def summarize_file(
    input_path: Path, output_path: Path | None, min_mask: int | None
) -> None:
    """Summarize the networks in ``input_path`` and write them to a new file."""
    result, source = load_networks(input_path, "Skipping")

    networks = result.networks
    if min_mask is not None:
        if min_mask == 0:
            print(
                "Warning: --min-mask 0 widens every entry to 0.0.0.0/0 "
                "(the default route)"
            )
        networks = apply_minimum_mask(networks, min_mask)

    summarized = summarize_networks(networks)
    out_path = get_output_path(input_path, output_path)
    write_text_file(out_path, networks_to_strings(summarized), source)

    input_count = len(result.networks)
    output_count = len(summarized)
    removed = input_count - output_count
    print(
        f"Input: {_plural(input_count, 'network')} -> "
        f"Output: {_plural(output_count, 'network')} "
        f"({removed} removed, {removed / input_count * 100:.1f}% reduction)"
    )
    if result.skipped_lines:
        print(f"Skipped {_plural(len(result.skipped_lines), 'invalid line')}")
    print(f"Output written to: {out_path}")


def _mask_length(value: str) -> int:
    try:
        mask = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not a number") from None
    if not 0 <= mask <= 32:
        raise argparse.ArgumentTypeError(f"must be between 0 and 32, got {mask}")
    return mask


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="subsum", description="Summarize IPv4 network lists for routing"
    )
    parser.add_argument("input_file", type=Path, help="Input file with network list")
    parser.add_argument(
        "-s",
        "--sort",
        action="store_true",
        help="Sort networks in place instead of summarizing "
        "(overwrites the input file and removes invalid lines)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file path (default: <input>_out.<ext>)",
    )
    parser.add_argument(
        "-m",
        "--min-mask",
        type=_mask_length,
        metavar="0-32",
        help="Widen networks longer than this prefix length to it before "
        "summarizing (adds addresses not in the input)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    # Echoed input lines may hold characters the console encoding lacks
    # (e.g. cp1252 when output is redirected on Windows); escape, don't crash.
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(errors="backslashreplace")

    args = build_parser().parse_args(argv)
    input_file: Path = args.input_file
    output: Path | None = args.output
    min_mask: int | None = args.min_mask

    try:
        if args.sort:
            if output is not None:
                raise CliError("--output cannot be used with --sort")
            if min_mask is not None:
                raise CliError("--min-mask cannot be used with --sort")
            sort_file(input_file)
        else:
            summarize_file(input_file, output, min_mask)
    except CliError as e:
        print(f"Error: {e}")
        return 1
    return 0
