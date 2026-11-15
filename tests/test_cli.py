"""End-to-end tests for the subsum command line."""

import codecs
import io
import runpy
import sys
from pathlib import Path

import pytest

from subsum.cli import main


def write(path: Path, text: str, encoding: str = "utf-8") -> Path:
    """Write text byte-for-byte, so line endings are exactly as given."""
    path.write_bytes(text.encode(encoding))
    return path


def run(capsys: pytest.CaptureFixture[str], *args: str | Path) -> tuple[int, str]:
    """Run the CLI and return its exit code and stdout. Nothing may go to stderr."""
    code = main([str(arg) for arg in args])
    out, err = capsys.readouterr()
    assert err == ""
    return code, out


# --- summarize ---------------------------------------------------------------


def test_summarize_readme_example(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(
        tmp_path / "networks.txt",
        "10.0.10.0/24\n10.0.11.0/24\n172.16.0.0/16\n172.16.100.100\n",
    )

    code, out = run(capsys, source)

    assert code == 0
    assert out.splitlines() == [
        "Input: 4 networks -> Output: 2 networks (2 removed, 50.0% reduction)",
        f"Output written to: {tmp_path / 'networks_out.txt'}",
    ]
    assert (tmp_path / "networks_out.txt").read_bytes() == (
        b"10.0.10.0/23\n172.16.0.0/16\n"
    )
    assert source.read_bytes().startswith(b"10.0.10.0/24\n")  # input untouched


def test_summarize_uses_singular_for_one_network(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "one.txt", "10.0.0.1\n")

    code, out = run(capsys, source)

    assert code == 0
    assert out.splitlines()[0] == (
        "Input: 1 network -> Output: 1 network (0 removed, 0.0% reduction)"
    )
    assert (tmp_path / "one_out.txt").read_bytes() == b"10.0.0.1\n"


def test_summarize_custom_output_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "in.txt", "10.0.10.0/24\n10.0.11.0/24\n")
    target = tmp_path / "routes.lst"

    code, out = run(capsys, source, "-o", target)

    assert code == 0
    assert f"Output written to: {target}" in out
    assert target.read_bytes() == b"10.0.10.0/23\n"
    assert not (tmp_path / "in_out.txt").exists()


def test_default_output_name_without_extension(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "networks", "10.0.0.0/24\n")

    code, _ = run(capsys, source)

    assert code == 0
    assert (tmp_path / "networks_out").read_bytes() == b"10.0.0.0/24\n"


def test_invalid_lines_warned_with_correct_line_numbers(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(
        tmp_path / "in.txt", "\n\n10.0.10.0/24\n\n# office\nbogus\n10.0.11.0/24\n"
    )

    code, out = run(capsys, source)

    assert code == 0
    lines = out.splitlines()
    assert lines[:2] == [
        "Warning: Skipping invalid line 5: '# office'",
        "Warning: Skipping invalid line 6: 'bogus'",
    ]
    assert "Skipped 2 invalid lines" in lines
    assert (tmp_path / "in_out.txt").read_bytes() == b"10.0.10.0/23\n"


def test_host_bits_warning(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(tmp_path / "in.txt", "10.0.10.0/24\n10.0.11.5/24\n")

    code, out = run(capsys, source)

    assert code == 0
    assert out.splitlines()[0] == (
        "Warning: Line 2: '10.0.11.5/24' has host bits set, using 10.0.11.0/24"
    )
    assert (tmp_path / "in_out.txt").read_bytes() == b"10.0.10.0/23\n"


def test_warnings_are_printed_in_line_order(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "in.txt", "10.0.0.5/24\nbogus\n10.0.1.7/24\n")

    _, out = run(capsys, source)

    assert [line.split(":")[1].strip() for line in out.splitlines()[:3]] == [
        "Line 1",
        "Skipping invalid line 2",
        "Line 3",
    ]


# --- errors ------------------------------------------------------------------


@pytest.mark.parametrize("content", ["", "\n\n   \n"])
def test_empty_file_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
):
    source = write(tmp_path / "empty.txt", content)

    code, out = run(capsys, source)

    assert code == 1
    assert out == f"Error: Input file '{source}' is empty\n"
    assert not (tmp_path / "empty_out.txt").exists()


def test_no_valid_entries_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "junk.txt", "junk\n# nothing here\n")

    code, out = run(capsys, source)

    assert code == 1
    assert out.splitlines() == [
        "Warning: Skipping invalid line 1: 'junk'",
        "Warning: Skipping invalid line 2: '# nothing here'",
        f"Error: No valid network entries found in '{source}'",
    ]
    assert not (tmp_path / "junk_out.txt").exists()


def test_missing_file_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    missing = tmp_path / "nope.txt"

    code, out = run(capsys, missing)

    assert code == 1
    assert out == f"Error: File '{missing}' not found\n"


def test_unreadable_input_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    code, out = run(capsys, tmp_path)  # a directory, not a file

    assert code == 1
    assert out.startswith(f"Error: Cannot read '{tmp_path}'")


def test_unwritable_output_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "in.txt", "10.0.0.0/24\n")

    code, out = run(capsys, source, "-o", tmp_path)  # a directory, not a file

    assert code == 1
    assert out.startswith(f"Error: Cannot write '{tmp_path}'")


# --- encodings and line endings ------------------------------------------------


def test_utf8_bom_is_read_and_kept(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(tmp_path / "in.txt", "\ufeff10.0.10.0/24\n10.0.11.0/24\n")

    code, out = run(capsys, source)

    assert code == 0
    assert "Warning" not in out
    assert (tmp_path / "in_out.txt").read_bytes() == codecs.BOM_UTF8 + (
        b"10.0.10.0/23\n"
    )


@pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be"])
def test_utf16_with_bom_is_read_and_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], encoding: str
):
    # What Windows PowerShell 5.1 writes for `Get-Content a.txt > b.txt`
    source = write(
        tmp_path / "in.txt", "\ufeff10.0.10.0/24\r\n10.0.11.0/24\r\n", encoding
    )

    code, out = run(capsys, source)

    assert code == 0
    assert "Warning" not in out
    written = (tmp_path / "in_out.txt").read_bytes()
    assert written.decode("utf-16") == "10.0.10.0/23\r\n"


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_line_endings_are_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], newline: str
):
    source = write(tmp_path / "in.txt", newline.join(["10.0.0.1", "9.9.9.0/24", ""]))

    code, _ = run(capsys, source)

    assert code == 0
    assert (tmp_path / "in_out.txt").read_bytes() == (
        f"9.9.9.0/24{newline}10.0.0.1{newline}".encode()
    )


def test_undecodable_bytes_do_not_crash(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = tmp_path / "in.txt"
    source.write_bytes(b"10.0.10.0/24\n\x81\xff\n10.0.11.0/24\n")

    code, out = run(capsys, source)

    assert code == 0
    assert "Warning: Skipping invalid line 2:" in out
    assert (tmp_path / "in_out.txt").read_bytes() == b"10.0.10.0/23\n"


def test_console_without_unicode_does_not_crash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Redirected output on Windows is cp1252; echoed lines must not crash it."""
    source = write(tmp_path / "in.txt", "10.0.0.0/24\n# \u043e\u0444\u0438\u0441\n")
    buffer = io.BytesIO()
    console = io.TextIOWrapper(buffer, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)

    code = main([str(source)])

    console.flush()
    assert code == 0
    assert b"'# \\u043e\\u0444\\u0438\\u0441'" in buffer.getvalue()


# --- min mask ----------------------------------------------------------------


def test_min_mask_summary_counts_original_entries(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "in.txt", "10.0.0.1\n10.0.0.50\n10.0.1.1\n10.0.1.50\n")

    code, out = run(capsys, source, "-m", "24")

    assert code == 0
    assert out.splitlines()[0] == (
        "Input: 4 networks -> Output: 1 network (3 removed, 75.0% reduction)"
    )
    assert (tmp_path / "in_out.txt").read_bytes() == b"10.0.0.0/23\n"


def test_min_mask_readme_example(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(
        tmp_path / "networks.txt",
        "192.168.100.128/25\n192.168.101.30\n192.168.106.0/23\n",
    )

    code, _ = run(capsys, source, "--min-mask", "24")

    assert code == 0
    assert (tmp_path / "networks_out.txt").read_bytes() == (
        b"192.168.100.0/23\n192.168.106.0/23\n"
    )


def test_min_mask_zero_warns(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(tmp_path / "in.txt", "10.0.0.0/24\n")

    code, out = run(capsys, source, "-m", "0")

    assert code == 0
    assert out.splitlines()[0] == (
        "Warning: --min-mask 0 widens every entry to 0.0.0.0/0 (the default route)"
    )
    assert (tmp_path / "in_out.txt").read_bytes() == b"0.0.0.0/0\n"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("33", "must be between 0 and 32, got 33"),
        ("-1", "must be between 0 and 32, got -1"),
        ("abc", "'abc' is not a number"),
    ],
)
def test_min_mask_rejects_bad_values(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], value: str, message: str
):
    source = write(tmp_path / "in.txt", "10.0.0.0/24\n")

    with pytest.raises(SystemExit) as exc_info:
        main([str(source), f"--min-mask={value}"])

    assert exc_info.value.code == 2
    assert message in capsys.readouterr().err


# --- sort in place -----------------------------------------------------------


def test_sort_in_place(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(
        tmp_path / "in.txt",
        "# keep me\n192.168.1.1\n10.0.0.0/8\n\nbogus\n10.0.0.0/8\n10.0.0.9/32\n",
    )

    code, out = run(capsys, source, "-s")

    assert code == 0
    assert out.splitlines() == [
        "Warning: Removing invalid line 1: '# keep me'",
        "Warning: Removing invalid line 5: 'bogus'",
        f"Sorted 4 networks in '{source}' (2 invalid lines removed)",
    ]
    assert source.read_bytes() == b"10.0.0.0/8\n10.0.0.0/8\n10.0.0.9\n192.168.1.1\n"
    assert not (tmp_path / "in_out.txt").exists()


def test_sort_clean_file_message(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    source = write(tmp_path / "in.txt", "10.0.0.2\r\n10.0.0.1\r\n")

    code, out = run(capsys, source, "--sort")

    assert code == 0
    assert out == f"Sorted 2 networks in '{source}'\n"
    assert source.read_bytes() == b"10.0.0.1\r\n10.0.0.2\r\n"


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        (["-o", "x.txt"], "Error: --output cannot be used with --sort\n"),
        (["-m", "24"], "Error: --min-mask cannot be used with --sort\n"),
    ],
)
def test_sort_rejects_incompatible_options(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], extra: list[str], message: str
):
    source = write(tmp_path / "in.txt", "10.0.0.50\n10.0.0.1\n")

    code, out = run(capsys, source, "-s", *extra)

    assert code == 1
    assert out == message
    assert source.read_bytes() == b"10.0.0.50\n10.0.0.1\n"


def test_sort_without_valid_entries_leaves_file_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "in.txt", "junk\n")

    code, out = run(capsys, source, "-s")

    assert code == 1
    assert (
        out.splitlines()[-1] == f"Error: No valid network entries found in '{source}'"
    )
    assert source.read_bytes() == b"junk\n"


# --- entry point -------------------------------------------------------------


def test_python_dash_m_entry_point(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    source = write(tmp_path / "in.txt", "10.0.10.0/24\n10.0.11.0/24\n")
    monkeypatch.setattr(sys, "argv", ["subsum", str(source)])

    with pytest.raises(SystemExit) as exc_info:
        runpy.run_module("subsum", run_name="__main__")

    assert exc_info.value.code == 0
    assert "Output written to:" in capsys.readouterr().out
