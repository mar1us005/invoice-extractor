"""Command line: invoice-extract factura.pdf alta.pdf --xlsx rezultat.xlsx"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .export import to_json, to_xlsx
from .service import MODES, extract_file
from .text import UnreadableDocument


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extrage și verifică datele din facturi PDF sau text.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--mode", choices=MODES, default="auto", help="auto = AI dacă există cheie, altfel reguli")
    parser.add_argument("--xlsx", type=Path, help="salvează rezultatul în Excel")
    args = parser.parse_args(argv)

    invoices = []
    for path in args.files:
        try:
            invoices.append(extract_file(path.read_bytes(), path.name, args.mode))
        except (OSError, UnreadableDocument) as error:
            print(f"{path}: {error}", file=sys.stderr)
            return 2
    if args.xlsx:
        args.xlsx.write_bytes(to_xlsx(invoices))
        print(f"Salvat: {args.xlsx}", file=sys.stderr)
    else:
        print(to_json(invoices))
    return 0 if all(invoice.ok for invoice in invoices) else 1


if __name__ == "__main__":
    raise SystemExit(main())
