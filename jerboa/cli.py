"""CLI interface for jerboa."""

from __future__ import annotations

import argparse
import sys

from jerboa.converter import (
    FORMATS,
    convert,
    detect_format_from_content,
    detect_format_from_extension,
    read_ndjson_streaming,
    write_ndjson_streaming,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="jerboa",
        description="Universal data format converter — CSV, TSV, JSON, NDJSON, YAML, TOML",
    )
    parser.add_argument(
        "file",
        nargs="?",
        default=None,
        help="Input file (reads from stdin if omitted and stdin is piped)",
    )
    parser.add_argument(
        "--to",
        required=True,
        choices=FORMATS,
        dest="to_format",
        help="Output format",
    )
    parser.add_argument(
        "--from",
        choices=FORMATS,
        dest="from_format",
        default=None,
        help="Input format (auto-detected if omitted)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        content, from_format = _read_input(args.file, args.from_format)
    except (FileNotFoundError, IsADirectoryError) as exc:
        print(f"jerboa: error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"jerboa: error: {exc}", file=sys.stderr)
        return 1

    # Streaming path: NDJSON → NDJSON (passthrough) or NDJSON large input
    if from_format == "ndjson" and args.to_format == "ndjson" and args.file is None:
        # Stream stdin directly
        for line in sys.stdin:
            line = line.strip()
            if line:
                sys.stdout.write(line + "\n")
        return 0

    try:
        output = convert(content, from_format, args.to_format)
    except Exception as exc:
        print(f"jerboa: error: {exc}", file=sys.stderr)
        return 1

    sys.stdout.write(output)
    return 0


def _read_input(
    filepath: str | None, from_format: str | None
) -> tuple[str, str]:
    """Read input content and determine format."""
    if filepath is not None:
        try:
            with open(filepath, "r") as f:
                content = f.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"file not found: {filepath}")
        except IsADirectoryError:
            raise IsADirectoryError(f"is a directory: {filepath}")

        if from_format is None:
            detected = detect_format_from_extension(filepath)
            if detected is None:
                detected = detect_format_from_content(content)
            from_format = detected
    else:
        if sys.stdin.isatty():
            raise ValueError(
                "no input provided. Pipe data via stdin or pass a file argument.\n"
                "Usage: cat data.csv | jerboa --to json\n"
                "       jerboa data.csv --to json"
            )
        content = sys.stdin.read()
        if from_format is None:
            from_format = detect_format_from_content(content)

    return content, from_format
