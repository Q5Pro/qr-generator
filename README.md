# qr-generator

Generate QR codes as ASCII art directly in your terminal. No external dependencies — pure Python standard library.

## Features

- Generates valid QR codes (versions 1–5, error correction M)
- Two display modes: block characters or half-block (denser)
- Supports URLs, text, and alphanumeric data
- Configurable border size and inverted colors
- Pure Python — zero dependencies

## Usage

```bash
python qr.py <text>
python qr.py <text> --dense
python qr.py <text> --border 4
python qr.py <text> --invert
python qr.py <text> --version 3
```

## Examples

```bash
python qr.py "https://astra-dev.com.tr"
python qr.py "https://discord.gg/codeshare" --dense
python qr.py "Hello World" --border 3
```

## Options

| Flag | Description |
|------|-------------|
| `--dense` | Use half-block chars (smaller output) |
| `--border N` | Border width in cells (default: 2) |
| `--invert` | Invert black/white |
| `--version N` | Force QR version 1–5 |

## Requirements

- Python 3.6+
- No external packages needed

## License

MIT — Made in [discord.gg/codeshare](https://discord.gg/codeshare) · [astra-dev.com.tr](https://astra-dev.com.tr)
