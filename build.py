"""template.html + data.json -> index.html; rehber_template.html + rehber_boxes.json -> rehber.html (veri sayfaya gömülür)."""
import json
from pathlib import Path
here = Path(__file__).parent


def embed(template, data_file, marker, out):
    d = json.loads((here / data_file).read_text())
    js = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (here / out).write_text((here / template).read_text().replace(marker, js))
    print(out, (here / out).stat().st_size, "bayt")


embed("template.html", "data.json", "/*DATA*/null", "index.html")
embed("rehber_template.html", "rehber_boxes.json", "/*BOXES*/null", "rehber.html")
