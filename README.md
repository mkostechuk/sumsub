A CLI tool to summarize IPv4 network lists for routing. Reduces the number of routing table entries by merging adjacent networks and removing redundant subnets.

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
subsum <input_file> [-o <output_file>]  #Summarize networks
subsum -s <file>                        #Sort networks in place
```

| Option | Description |
|--------|-------------|
| `-o, --output <file>` | Custom output file (default: `<input>_out.<ext>`) |
| `-s, --sort` | Sort networks in place instead of summarizing |

## How It Works

**Input file:** One IPv4 network (CIDR) or IP address per line. Invalid lines are skipped with a warning.

**Summarization:**
- Merges adjacent networks where possible
- Removes networks that are subnets of other networks in the list
- Never includes networks that weren't in the original input
- Outputs sorted list to file

**Console output:** Shows input/output counts and compression ratio.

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

## Testing

```bash
uv run pytest tests/ -v
```