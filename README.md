# subsum

A CLI tool to summarize IPv4 network lists for routing. It merges adjacent networks and drops networks that are already covered by others, so the routing table needs fewer entries. The summarized list always covers exactly the same addresses as the input, never more.

## Running the Tool

### Option 1: Run with uv (no installation needed)

The easiest way to use the tool. Works the same on Windows, macOS, and Linux:

```bash
uv run subsum <input_file> [options]
```

### Option 2: Install globally

Install once, then use `subsum` directly:

```bash
uv tool install .
subsum <input_file> [options]
```

## Command Options

```bash
subsum <input_file> [-o <output_file>] [-m <0-32>]  # Summarize networks
subsum -s <file>                                    # Sort networks in place (destructive!)
```

| Option | Description |
|--------|-------------|
| `-o, --output <file>` | Custom output file (default: `<input>_out.<ext>`) |
| `-s, --sort` | Sort the input file in place instead of summarizing. **Destructive**, see [below](#sorting-in-place--s-is-destructive) |
| `-m, --min-mask <0-32>` | Widen networks longer than this prefix length to it before summarizing. **Adds addresses that were not in the input** |

`-s` cannot be combined with `-o` or `-m`.

## How It Works

**Input file:** One IPv4 network (CIDR) or IP address per line. Netmask notation such as `10.0.0.0/255.255.255.0` also works.
- Blank lines are ignored.
- Any other line that is not an IPv4 address or network, including `#` comments and IPv6, is skipped with a warning that gives its line number.
- An entry with host bits set, such as `10.0.11.5/24`, is read as its network (`10.0.11.0/24`) with a warning.
- The file can be UTF-8 (with or without BOM) or UTF-16 with BOM, which is what Windows PowerShell 5.1's `>` writes. The output uses the same encoding and line endings as the input.

**Summarization:**
- Removes duplicates and networks contained in other networks in the list
- Merges networks into a larger one only when the input covers all of it
- Never includes addresses that were not in the original input (unless you use `-m`)
- Writes a sorted list, one entry per line. Single addresses (/32) are written as plain IPs

**Minimum mask (`-m`):** Widens every network that is more specific than the given mask to that size, then summarizes. Useful for normalizing granularity, but unlike plain summarization it **does add addresses**: `-m 24` turns `10.0.0.1` into all of `10.0.0.0/24`. `-m 0` turns everything into `0.0.0.0/0` (the default route) and prints a warning.

**Console output:** All messages, including warnings and errors, go to stdout. The summary shows how many entries were read and written, and how many invalid lines were skipped.

**Exit codes:** `0` on success. `1` if the input file is missing, unreadable, empty or has no valid entries, or the output cannot be written. `2` for invalid command-line arguments.

## Sorting in Place (`-s`) Is Destructive

> [!WARNING]
> `-s` overwrites the input file. There is no backup and no undo. Keep a copy (or commit the file to git) before using it.

What `-s` does to the file:
- **Deletes** every invalid line, including `#` comments, and every blank line. Each deleted line gets a `Removing invalid line` warning.
- Rewrites entries in normalized form: `10.0.11.5/24` becomes `10.0.11.0/24`, and `10.0.0.1/32` becomes `10.0.0.1`.
- Keeps duplicates. Only the order changes, it does not summarize.

If the file has no valid entries, it is left untouched.

**Example:**
```
# office
192.168.1.1
10.0.0.0/8
bogus
```
```bash
uv run subsum -s networks.txt
```
```
Warning: Removing invalid line 1: '# office'
Warning: Removing invalid line 4: 'bogus'
Sorted 2 networks in 'networks.txt' (2 invalid lines removed)
```
The file now contains only:
```
10.0.0.0/8
192.168.1.1
```

## Example

**Input (networks.txt):**
```
10.0.10.0/24
10.0.11.0/24
172.16.0.0/16
172.16.100.100
```

**Run:**
```bash
uv run subsum networks.txt
```

**Console:**
```
Input: 4 networks -> Output: 2 networks (2 removed, 50.0% reduction)
Output written to: networks_out.txt
```

**Output (networks_out.txt):**
```
10.0.10.0/23
172.16.0.0/16
```

## Example with Minimum Mask

**Input (networks.txt):**
```
192.168.100.128/25
192.168.101.30
192.168.106.0/23
```

**Run:**
```bash
uv run subsum networks.txt -m 24
```

**After `-m 24` expansion:**
```
192.168.100.0/24  (expanded from /25)
192.168.101.0/24  (expanded from /32)
192.168.106.0/23  (unchanged, /23 > /24)
```

**Output (networks_out.txt):**
```
192.168.100.0/23
192.168.106.0/23
```

## Development

```bash
uv run pytest                  # run tests
uv run pytest --cov=subsum     # run tests with coverage
uv run ruff check .            # lint
uv run ruff format .           # format
uv run pyright                 # type check (strict; same engine as Pylance)
```
