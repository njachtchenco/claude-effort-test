# claude-effort-test

Claude Code has five effort levels: low, medium, high, xhigh (extra high) and max. This gives the same prompt to all
five, hides which level made what, and lets you rank them blind.

It's the setup from my reel, where I ranked five pixel cities and put every one in the exact order of effort.

## What's in it

| File | What it does |
|---|---|
| `prompt.txt` | the prompt. Swap in your own |
| `run_levels.py` | runs it at all 5 levels, two runs each |
| `blind.py` | hides the labels, then tells you what you picked |

## Before you start

- You need [Claude Code](https://code.claude.com/docs), signed in, and Python 3.9 or newer. Mac or Linux.
- **It uses a lot.** My ten runs took 3 hours 40 minutes and came to about $55 at API prices, $35 of it on the two max
  runs. On a plan, that comes out of your usage limits. Start smaller with `--runs 1` or by leaving out max.
- Claude works on its own during a run, in an empty folder, in Claude Code's auto mode. It can't use `open`, script your
  apps or take screenshots of your screen. Your own CLAUDE.md, skills and plugins are switched off, so everybody's test
  starts from the same place.

## Run it

```
git clone https://github.com/njachtchenco/claude-effort-test
cd claude-effort-test
python3 run_levels.py
```

It tells you how many runs it's about to do and asks before it starts. You can stop it any time: run the same command
and it carries on where it left off.

Smaller versions:

```
python3 run_levels.py --runs 1
python3 run_levels.py --levels low,medium,high,xhigh
```

Don't look in the `results` folder yet. When it's done:

```
python3 blind.py
```

Open the page it names, try everything, and click the letters from best to worst. It gives you one last line to run,
which shows the level, time and cost behind each letter:

```
python3 blind.py --reveal C,E,D,A,B
```

Your prompt should ask for something you can open in a browser, since that's what the blind page shows.

## What I got

The prompt was "Build a 3D pixel city I can fly through, in one HTML page.", on Opus 5.6, on 29 December 2026.

| My blind pick | Level | Time, both runs | At API prices, both runs |
|---|---|---|---|
| 1st | max | 82.2 and 53.5 min | $21.22 and $13.99 |
| 2nd | xhigh | 16.6 and 15.4 min | $3.57 and $3.91 |
| 3rd | high | 11.9 and 12.2 min | $2.91 and $2.78 |
| 4th | medium | 7.1 and 7.8 min | $1.70 and $1.81 |
| 5th | low | 6.4 and 7.2 min | $1.56 and $1.47 |

What I took from it: if you're going back and forth with Claude, medium is fine. If you want it done right in one shot,
start with extra high. Type `/effort` in Claude Code to switch.

That's one prompt and one person's taste. Your kind of work might come out differently, which is why this is here.

The files are a cleaned up version of what I ran, so they work on any computer. Mine also put a screenshot of each city on the
ranking page.

## Credit

- The format is Nate Herk's: [I Had Opus 5.6 Build Me the Same Game at Every Effort
  Level](https://www.youtube.com/watch?v=tQfzIHSw2ds).
- Andrej Karpathy's [post](https://karpathy.bearblog.dev/hacker-tube/) saying he keeps Opus 5.5 on medium by default is
  what I was checking.
- Thariq Shihipar's [Spending your effort](https://claude.dev/blog/spending-your-effort/) is worth reading on when each
  level pays off.

MIT license. Made by [@nick.jach](https://www.instagram.com/nick.jach).
