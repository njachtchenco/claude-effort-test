#!/usr/bin/env python3
"""Hide which effort level made which page, so you can rank them honestly. Run it after run_levels.py.

  python3 blind.py                        copies every page under a letter and builds results/blind/index.html
  python3 blind.py --reveal C,E,D,A,B     your ranking, best to worst: says which level each letter was

One letter per level, with all of that level's runs. The letters are drawn once, so running it again keeps them.
They're written down in results/blind-key.json: don't open that one first.
"""
import argparse
import html
import json
import pathlib
import random
import re
import shlex
import shutil
import sys

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rank them blind</title><style>
*{box-sizing:border-box}body{margin:0;background:#161513;color:#efe9de;font:400 18px/1.5 system-ui,sans-serif;padding:40px 24px 200px}
main{max-width:760px;margin:auto}h1{font-size:34px;margin:0 0 8px}p{color:#aaa398;margin:0 0 28px}
section{display:flex;gap:14px;align-items:center;margin-bottom:14px;flex-wrap:wrap}h2{font-size:44px;line-height:1;margin:0;color:#f0a53a;width:56px}
a{color:inherit;text-decoration:none;background:#262421;border-radius:14px;padding:18px 26px;flex:1;min-width:150px;text-align:center}
a:hover,a:focus-visible,button:focus-visible{outline:3px solid #f0a53a}a:visited{color:#aaa398}
footer{position:fixed;inset:auto 0 0 0;background:#1c1a18;padding:18px 24px;display:flex;gap:10px;align-items:center;justify-content:center;flex-wrap:wrap}
button{font:600 20px/1 system-ui,sans-serif;min-width:52px;height:52px;padding:0 16px;border-radius:12px;border:0;background:#33302b;color:#efe9de;cursor:pointer}
button:disabled{opacity:.3;cursor:default}#out{min-width:220px;text-align:center;font-weight:600}code{display:block;width:100%;text-align:center;color:#f0a53a;min-height:1.5em}
</style></head><body><main><h1>Which one wins?</h1><p>Each letter is one effort level. Open every page and use it, then click the letters
from best to worst. Judge a letter by all of its pages, not just the best one.</p>
__ROWS__</main><footer><span>Best to worst:</span><span id="b"></span><span id="out"></span><button id="undo">Undo</button><code id="cmd"></code></footer>
<script>
const L=__LETTERS__,b=document.getElementById("b"),o=document.getElementById("out"),c=document.getElementById("cmd");let r=[];
L.forEach(l=>{const x=document.createElement("button");x.textContent=l;x.style.marginRight="8px";x.onclick=()=>{r.push(l);d()};b.append(x)});
function d(){[...b.children].forEach(x=>x.disabled=r.includes(x.textContent));o.textContent=r.join(" > ");
c.textContent=r.length===L.length?"python3 blind.py --reveal "+r.join(",")+__EXTRA__:""}
document.getElementById("undo").onclick=()=>{r.pop();d()};d();
</script></body></html>
"""


def finished(results):
    """{level: [its finished runs]}, from the folders run_levels.py wrote."""
    runs = {}
    for f in sorted(results.glob("*/summary.json")):
        m = re.fullmatch(r"(low|medium|high|xhigh|max)-(\d+)", f.parent.name)
        if m:
            runs.setdefault(m[1], []).append(f.parent)
    return runs


def main_page(work):
    pages = sorted((p for p in work.rglob("*.html") if "node_modules" not in p.parts), key=lambda p: (p.name != "index.html", len(p.parts), str(p)))
    return pages[0] if pages else None


def reveal(results, key, ranking):
    letters = [x.strip().upper() for x in ranking.split(",") if x.strip()]
    if sorted(letters) != sorted(key):
        sys.exit(f"Give all of {', '.join(sorted(key))}, once each, best to worst")
    print("Your ranking, best to worst:")
    for i, letter in enumerate(letters, 1):
        s = [json.loads((results / r / "summary.json").read_text()) for r in key[letter]["runs"]]
        nums = "   ".join(f"{x['minutes']} min, ${x['api_price_usd']:.2f}" for x in s)
        print(f"  {i}. {letter} = {key[letter]['level']:<7} {nums}")
    print("(costs at API prices)")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--results", default="results", help="the folder run_levels.py wrote (default: results)")
    a.add_argument("--reveal", metavar="LETTERS", help="your ranking, best to worst, like C,E,D,A,B")
    a = a.parse_args()
    results = pathlib.Path(a.results).resolve()
    key_file, out = results / "blind-key.json", results / "blind"
    key = json.loads(key_file.read_text()) if key_file.exists() else None
    if a.reveal:
        if not key:
            sys.exit("Nothing to reveal yet: run python3 blind.py first")
        return reveal(results, key, a.reveal)

    runs = finished(results)
    if len(runs) < 2:
        sys.exit(f"Need finished runs from at least two levels in {results}. Run python3 run_levels.py first")
    rng = random.SystemRandom()
    if not key:
        levels = list(runs)
        rng.shuffle(levels)
        key = {letter: {"level": lv, "runs": rng.sample([r.name for r in runs[lv]], len(runs[lv]))} for letter, lv in zip("ABCDE", levels)}
        key_file.write_text(json.dumps(key, indent=1) + "\n")
    elif {r for k in key.values() for r in k["runs"]} != {r.name for rs in runs.values() for r in rs}:
        sys.exit(f"There are different runs now than when the letters were drawn. To draw again, delete {key_file}")

    rows = []
    for letter, k in key.items():
        links = []
        for i, run in enumerate(k["runs"], 1):
            page = main_page(results / run / "work")
            if not page:
                links.append(f"<span>{letter}{i} made no page</span>")
                continue
            work, copy = results / run / "work", out / f"{letter}{i}"
            shutil.copytree(work, copy, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", ".git"))
            spot = copy / page.relative_to(work)
            # every tab gets the same name, so the title can't give a page away
            spot.write_text(re.sub(r"<title>.*?</title>", "<title>Page</title>", spot.read_text(encoding="utf-8"), count=1, flags=re.S | re.I), encoding="utf-8")
            links.append(f'<a href="{html.escape(spot.relative_to(out).as_posix())}" target="_blank">Open {letter}{i}</a>')
        rows.append(f"<section><h2>{letter}</h2>{''.join(links)}</section>")
    extra = "" if a.results == "results" else f" --results {shlex.quote(a.results)}"
    (out / "index.html").write_text(PAGE.replace("__ROWS__", "\n".join(rows)).replace("__LETTERS__", json.dumps(list(key)))
                                    .replace("__EXTRA__", json.dumps(extra).replace("<", "\\u003c")), encoding="utf-8")
    print(f"Open this in your browser: {out / 'index.html'}\nRank them there, then run the line it gives you.")


if __name__ == "__main__":
    main()
