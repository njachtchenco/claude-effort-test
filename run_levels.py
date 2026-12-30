#!/usr/bin/env python3
"""Give Claude Code one prompt at every effort level and keep what each one makes.

  python3 run_levels.py                            prompt.txt, all 5 levels, 2 runs each
  python3 run_levels.py --runs 1                   half the time and half the usage
  python3 run_levels.py --levels medium,xhigh      only these levels
  python3 run_levels.py --prompt mine.txt --out results/mine

One run at a time, each in its own empty folder with a random name, moved out before the next one starts, so no run can
find another's work. Finished runs are skipped: stop it any time and run the same command to carry on. Mac and Linux.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

LEVELS = ["low", "medium", "high", "xhigh", "max"]
# The second pass runs in a different order, so no level always gets the same time of day.
PASSES = [["medium", "low", "xhigh", "high", "max"], ["high", "xhigh", "low", "medium", "max"]]
# Claude works on its own here, so it can't open apps, script them or photograph your screen.
DENY = ["Bash(open *)", "Bash(xdg-open *)", "Bash(osascript *)", "Bash(screencapture *)"]
# Settings from your shell that would change the effort or the session. Sign-in settings stay.
KEEP = ("CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_", "CLAUDE_CONFIG_DIR")


def clean_env():
    return {k: v for k, v in os.environ.items()
            if k != "MAX_THINKING_TOKENS" and (not k.startswith("CLAUDE") or k.startswith(KEEP))}


def tmp_names():
    try:
        return set(os.listdir("/tmp"))
    except OSError:
        return set()


def run_once(claude, prompt, model, mode, level, dest):
    work = pathlib.Path(tempfile.mkdtemp(prefix="page-"))
    cmd = [claude, "-p", prompt, "--model", model, "--effort", level, "--safe-mode", "--permission-mode", mode,
           "--disallowedTools", *DENY, "--no-session-persistence", "--output-format", "stream-json", "--verbose"]
    before, started = tmp_names(), dt.datetime.now().astimezone()
    dest.mkdir(parents=True)
    with open(dest / "stream.jsonl", "w") as out, open(dest / "stderr.txt", "w") as err:
        code = subprocess.run(cmd, cwd=work, env=clean_env(), stdin=subprocess.DEVNULL, stdout=out, stderr=err).returncode
    shutil.move(str(work), str(dest / "work"))

    # Claude often tests its page from a folder of its own in /tmp. Those move out too, or a later run could find them.
    # Only what's new since the start, yours, and named in this run's own log.
    log = (dest / "stream.jsonl").read_text()
    for name in sorted(tmp_names() - before):
        p = pathlib.Path("/tmp") / name
        if re.search(r"/tmp/" + re.escape(name) + r"(?![\w.-])", log) and not p.is_symlink() and p.stat().st_uid == os.getuid():
            (dest / "tmp").mkdir(exist_ok=True)
            shutil.move(str(p), str(dest / "tmp" / name))

    events = [json.loads(line) for line in log.splitlines() if line.startswith("{")]
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    summary = {"run": dest.name, "level": level, "model": model, "started": started.isoformat(timespec="seconds"),
               "minutes": round(res.get("duration_ms", 0) / 60000, 1), "api_price_usd": round(res.get("total_cost_usd") or 0, 2),
               "turns": res.get("num_turns"), "output_tokens": (res.get("usage") or {}).get("output_tokens")}
    # A failed run (a usage limit, a dropped connection) keeps its files but can't pass for a result.
    ok = code == 0 and bool(res) and not res.get("is_error")
    (dest / ("summary.json" if ok else "FAILED.json")).write_text(json.dumps(summary, indent=1) + "\n")
    return ok, summary, res.get("result") or (dest / "stderr.txt").read_text()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--prompt", default="prompt.txt", help="a text file (default: prompt.txt)")
    a.add_argument("--out", default="results", help="where the runs go (default: results)")
    a.add_argument("--levels", default=",".join(LEVELS), help="comma separated (default: all five)")
    a.add_argument("--runs", type=int, default=2, help="runs per level (default: 2)")
    a.add_argument("--model", default="claude-opus-5-6")
    a.add_argument("--permission-mode", default="auto", help="Claude Code's own setting (default: auto)")
    a.add_argument("--yes", action="store_true", help="don't ask before starting")
    a = a.parse_args()

    levels = [x.strip() for x in a.levels.split(",") if x.strip()]
    if not levels or set(levels) - set(LEVELS) or a.runs < 1:
        sys.exit(f"--levels takes any of {', '.join(LEVELS)}, and --runs is 1 or more")
    claude = shutil.which("claude")
    if not claude:
        sys.exit("Can't find Claude Code. Install it first: https://code.claude.com/docs")
    if "--safe-mode" not in subprocess.run([claude, "--help"], capture_output=True, text=True).stdout:
        sys.exit("Your Claude Code is too old for this (it needs --safe-mode). Run: claude update")
    try:
        prompt = pathlib.Path(a.prompt).read_text().strip()
    except OSError as e:
        sys.exit(f"Can't read the prompt: {e}")

    out = pathlib.Path(a.out).resolve()
    names = [f"{lv}-{i + 1}" for i in range(a.runs) for lv in PASSES[i % 2] if lv in levels]
    todo = [n for n in names if not (out / n / "summary.json").exists()]
    print(f'Prompt: "{prompt[:200]}"\n{len(todo)} runs to go, {len(names) - len(todo)} done already. Results in {out}')
    if todo and not a.yes:
        print("Each run is a full Claude Code session and counts toward your usage. My ten runs took 3 hours 40 minutes\n"
              "and came to about $55 at API prices, $35 of it on the two max runs.")
        if input("Start? [y/N] ").strip().lower() not in ("y", "yes"):
            sys.exit("Nothing started.")

    for name in todo:
        dest = out / name
        if dest.exists():  # stopped or failed last time: kept beside it, not mixed in
            dest.rename(dest.with_name(f"{name}.unfinished-{int(time.time())}"))
        print(f"{dt.datetime.now():%H:%M}  {name} ...", flush=True)
        ok, s, said = run_once(claude, prompt, a.model, a.permission_mode, name.rsplit("-", 1)[0], dest)
        if not ok:
            sys.exit(f"       {name} failed, so I stopped. What Claude Code said:\n{said.strip()[-600:]}\nRun the same command to carry on.")
        print(f"       {s['minutes']} min, ${s['api_price_usd']:.2f} at API prices", flush=True)
    print("\nAll done. Don't look in the results folder yet. Next: python3 blind.py" + (f" --results {shlex.quote(a.out)}" if a.out != "results" else ""))


if __name__ == "__main__":
    main()
