import argparse
import json
from pathlib import Path
from . import render_editor, render_pdf


def main():
    parser = argparse.ArgumentParser(description="Create an offline editor or PDF for a single scan")
    parser.add_argument("input", type=Path)
    parser.add_argument("--client", required=True)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    profile = json.loads(args.profile.read_text(encoding="utf-8")) if args.profile else None
    opts = {"client": args.client, "profile": profile}
    if args.out.suffix.lower() == ".pdf":
        args.out.write_bytes(render_pdf(payload, **opts))
    elif args.out.suffix.lower() == ".html":
        args.out.write_text(render_editor(payload, **opts), encoding="utf-8")
    else:
        parser.error("Use a .pdf or .html output")


if __name__ == "__main__":
    main()
