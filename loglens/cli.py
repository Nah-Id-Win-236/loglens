"""The free local command-line interface. No cloud credentials required."""

import argparse
import json
import os
import sys
from pathlib import Path

from pydantic import ValidationError

from . import __version__
from .ai import model_status
from .reports import text_report
from .schemas import MAX_LOG_CHARS, AnalyzeRequest
from .service import analyze_log
from .store import Store


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="loglens", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="Start the local browser app")
    serve.add_argument("--port", type=int, default=8000)
    analyze = commands.add_parser("analyze", help="Analyse a UTF-8/UTF-16 log or stdin")
    analyze.add_argument("file", help="Log filename, or - for stdin")
    analyze.add_argument("--format", choices=["text", "json"], default="text")
    analyze.add_argument("--output", type=Path)
    analyze.add_argument(
        "--db", type=Path, default=Path(os.environ.get("LOGLENS_DB", ".local/loglens.db"))
    )
    analyze.add_argument("--ai", action="store_true", help="Use an installed local Ollama model")
    commands.add_parser("doctor", help="Check the local AI connection and model")
    args = parser.parse_args(argv)
    if args.command == "serve":
        import uvicorn

        uvicorn.run("loglens.app:app", host="127.0.0.1", port=args.port)
        return 0
    if args.command == "doctor":
        print(json.dumps(model_status(), indent=2))
        return 0
    try:
        if args.file == "-":
            text = sys.stdin.read(MAX_LOG_CHARS + 1)
            filename = "stdin.log"
        else:
            path = Path(args.file)
            if path.stat().st_size > 800_000:
                raise ValueError("Choose a log smaller than 800 KB.")
            data = path.read_bytes()
            encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
            text, filename = data.decode(encoding), path.name
        payload = AnalyzeRequest(text=text, filename=filename, use_ai=args.ai)
        result = analyze_log(payload, Store(args.db))
        output = result.model_dump_json(indent=2) if args.format == "json" else text_report(result)
        if args.output:
            args.output.write_text(output, encoding="utf-8")
        else:
            print(output)
        return 0
    except (OSError, ValueError, ValidationError) as error:
        print(f"loglens: {error}", file=sys.stderr)
        return 2
