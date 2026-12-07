"""Uygulama rehberi için ekran görüntüsü + öğe konumları.

Backend çalışırken (http://localhost:8000): python3 rehber_capture.py
Çıktı: img/rehber/<ekran>.jpg ve rehber_boxes.json (her öğenin görüntü içindeki konumu, % olarak).
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
OUT = HERE / "img" / "rehber"
OUT.mkdir(parents=True, exist_ok=True)

# Yol: [[css, sıra], ...] bir önceki öğenin içinde aranır. frac: öğenin içinde kesir kutu [x0, y0, x1, y1].
MAIN = [["main", 0]]
SCREENS = {
    "kenar": {"tab": None, "root": [["aside", 0]], "items": {
        "k1": [["fieldset", 0]], "k2": [["fieldset", 1]], "k3": [["fieldset", 2]], "k4": [["fieldset", 3]],
        "k5": [["button.primary", 0]], "k6": [[".report-btns", 0]],
    }},
    "ust": {"tab": None, "root": [[".topbar", 0]], "items": {
        "u1": [[".tabs", 0]], "u2": [[".badges .badge", 0]], "u3": [[".badges .badge", 1]],
        "u4": [[".badges .badge", 2]], "u5": [[".badges .badge", 3]],
    }},
    "genel": {"tab": "Genel bakış", "root": MAIN, "items": {
        **{f"g{i + 1}": [[".tile", i]] for i in range(8)},
        "g9": [[".grid2 .panel", 0]], "g10": [[".grid2 .panel", 1]], "g11": [["main > .panel", 0]],
    }},
    "gelir": {"tab": "Gelir", "root": MAIN, "items": {
        "r1": [[".cards .card", 0]], "r2": [[".cards .card", 1]], "r3": [[".cards .card", 2]], "r4": [[".cards .card", 3]],
        "r5": [[".grid2 .panel", 0]], "r6": [[".grid2 .panel", 1]],
    }},
    "plan": {"tab": "Şarj planı", "root": MAIN, "items": {
        "p1": [[".panel select", 0]],
        "p2": [[".panel .echarts-for-react", 0]], "p2f": [0, 0, 1, .06],
        "p3": [[".panel .echarts-for-react", 0]], "p3f": [0, .1, 1, .5],
        "p4": [[".panel .echarts-for-react", 0]], "p4f": [0, .52, 1, .88],
        "p5": [[".panel .echarts-for-react", 0]], "p5f": [0, .93, 1, 1],
    }},
    "yatirim": {"tab": "Yatırım", "root": MAIN, "items": {
        "y1": [["label.f.inline", 0]], "y2": [[".panel", 0], [".echarts-for-react", 0]],
        "y3": [[".panel", 0], [".tbl-wrap", 0]], "y4": [[".panel", 1], [".echarts-for-react", 0]],
        "y5": [[".panel", 1], [".tbl-wrap", 0]],
    }},
    "saglik": {"tab": "Batarya sağlığı", "root": MAIN, "items": {
        "s1": [[".seg", 0]], "s2": [[".racks", 0]], "s3": [["main > .grid2", 0], [".panel", 0]],
        "s4": [["main > .grid2", 0], [".panel", 1]], "s5": [["main > .grid2", 1], [".echarts-for-react", 0]],
        "s6": [["main > .grid2", 1], [".echarts-for-react", 1]], "s7": [["main > .grid2", 1], [".panel", 1]],
    }},
    "saha": {"tab": "SAHA", "root": MAIN, "items": {
        "f1": [[".racks", 0]], "f2": [["main > .grid2", 0], [".panel", 0]],
        "f3": [[".anom", 0]], "f4": [["main > .grid2", 1], [".panel", 1]],
    }},
    "garanti": {"tab": "Garanti", "root": MAIN, "items": {
        "w1": [[".panel .badges", 0]], "w2": [[".witem", 0]], "w3": [[".wlist", 0]],
    }},
    "gorevler": {"tab": "Görevler", "root": MAIN, "items": {
        "t1": [[".kanban .colh", 0]], "t2": [[".kcard", 0]], "t3": [[".kcard .krow input", 0]],
        "t4": [[".kcard .krow button", 1]], "t5": [[".kdetail", 0]], "t6": [[".kanban .col", 3]],
    }},
    "kaynaklar": {"tab": "Veri kaynakları", "root": MAIN, "items": {
        "c1": [[".panel .badges", 0]], "c2": [[".tbl thead", 0]], "c3": [[".tbl tbody tr", 0]],
    }},
}

BOX_JS = """([root, path, frac]) => {
  const find = (start, steps) => { let el = start; for (const [css, i] of steps) { el = el.querySelectorAll(css)[i]; if (!el) return null; } return el; };
  const r = find(document, root), el = find(r, path) || find(document, path);
  if (!r || !el) return null;
  const R0 = r.getBoundingClientRect(), tb = r.tagName === "MAIN" ? r.querySelector(".topbar") : null;
  const top0 = tb ? tb.getBoundingClientRect().bottom + 2 : R0.top;
  const bottom = Math.max(...[...r.children].map(c => c.getBoundingClientRect().bottom)) + 18;
  const R = { left: R0.left, top: top0, width: R0.width, height: Math.min(R0.bottom, bottom) - top0 }; let b = el.getBoundingClientRect();
  let x = b.left - R.left, y = b.top - R.top, w = b.width, h = b.height;
  if (frac) { x += w * frac[0]; y += h * frac[1]; w *= frac[2] - frac[0]; h *= frac[3] - frac[1]; }
  const p = v => Math.round(v * 1000) / 10;
  return { x: p(x / R.width), y: p(y / R.height), w: p(w / R.width), h: p(h / R.height), text: el.innerText.slice(0, 80) };
}"""

CLIP_JS = """(root) => {
  let r = document; for (const [css, i] of root) r = r.querySelectorAll(css)[i];
  const R = r.getBoundingClientRect(), tb = r.tagName === "MAIN" ? r.querySelector(".topbar") : null;
  const top0 = tb ? tb.getBoundingClientRect().bottom + 2 : R.top;
  const bottom = Math.max(...[...r.children].map(c => c.getBoundingClientRect().bottom)) + 18;
  return { x: R.left + scrollX, y: top0 + scrollY, width: R.width, height: Math.min(R.bottom, bottom) - top0 };
}"""

boxes = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1000}, device_scale_factor=1.5, color_scheme="light")
    pg.goto("http://localhost:8000/")
    pg.wait_for_selector(".tile", timeout=120000)
    pg.wait_for_timeout(1500)
    for key, spec in SCREENS.items():
        tab = spec["tab"]
        if tab == "SAHA":
            pg.get_by_role("tab", name="Batarya sağlığı").click()
            pg.get_by_role("button", name="Gerçek saha verisi").click()
            pg.wait_for_selector("text=Zenodo 13715694", timeout=120000)
        elif tab:
            pg.get_by_role("tab", name=tab).click()
        if tab == "Yatırım":
            pg.wait_for_selector("table[data-ready]", timeout=120000)
        if tab == "Görevler":
            pg.locator(".kcard button.link").first.click()
        pg.wait_for_timeout(1800)
        root = spec["root"]
        pg.evaluate("window.scrollTo(0, 0)")
        clip = pg.evaluate(CLIP_JS, root)
        pg.screenshot(path=str(OUT / f"{key}.jpg"), type="jpeg", quality=84, animations="disabled", clip=clip, full_page=True)
        boxes[key] = {}
        for item, path in spec["items"].items():
            if item.endswith("f"):
                continue
            bx = pg.evaluate(BOX_JS, [root, path, spec["items"].get(item + "f")])
            if bx is None:
                print("BULUNAMADI", key, item)
                continue
            boxes[key][item] = bx
            print(key, item, bx["x"], bx["y"], "|", bx.pop("text").replace("\n", " / ")[:70])
    b.close()

(HERE / "rehber_boxes.json").write_text(json.dumps(boxes, ensure_ascii=False, indent=1))
print("ok", len(boxes), "ekran")
