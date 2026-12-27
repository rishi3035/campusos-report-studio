"""Build a self-contained editor from a validated report."""
import base64
import json
import re
from io import BytesIO
from pathlib import Path

from jsonschema import Draft202012Validator
from PIL import Image

BASE = Path(__file__).resolve().parent


def read(name):
    return (BASE / name).read_text(encoding="utf-8")


def binary(name):
    return base64.b64encode((BASE / name).read_bytes()).decode("ascii")


VALIDATOR = Draft202012Validator(json.loads(read("report.schema.json")))


def validate(data):
    error = next(VALIDATOR.iter_errors(data), None)
    if error:
        # Avoid echoing sensitive evidence and logo bytes into job logs.
        raise ValueError(f"Invalid report field {error.json_path} ({error.validator})")
    scan = data["scan"]
    if scan["totalFindings"] != len(data["findings"]) or scan["score"] > scan["maximum"]:
        raise ValueError("Inconsistent findings count or score")
    logo = data["branding"]["logo"]
    if logo not in ("CampusOS", ""):
        header, encoded = logo.split(",", 1)
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > 3 * 1024**2:
            raise ValueError("Logo exceeds 3 MB")
        kind = header.split("/")[1].split(";")[0].upper()
        with Image.open(BytesIO(raw), formats=[kind]) as image:
            if image.width * image.height > 10_000_000 or getattr(image, "is_animated", False):
                raise ValueError("Use a static logo of at most 10 megapixels")
            image.load()


def build(data):
    validate(data)
    curves = "".join(
        f'<path d="M-10 {580+i*8} C220 {788-i*9} 540 {519+i*14} 815 {395+i*6}"/>'
        for i in range(19)
    )
    parts = {
        "LOGO": binary("CampusOS.png"),
        "DATA": json.dumps({**data, "compact": not data["source"]["generator"]}, ensure_ascii=False).replace("<", r"\u003c"),
        "CSS": read("report.css").replace("@@FONT@@", binary("Inter.ttf")),
        "JS": read("report.js") + "\n" + read("editor.js"),
        "LICENSE": read("OFL.txt"),
        "SVG": read("cover.svg").replace("<!--CURVES-->", curves),
    }
    return re.sub(r"@@(\w+)@@", lambda m: parts[m[1]], read("shell.html"))
