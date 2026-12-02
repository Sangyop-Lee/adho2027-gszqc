"""Scores every run in results/ against the manual coding in gsz/gold, and adds up its cost.

For each workflow and code, on the dev set, the test set and all 227 biographies: Cohen's κ over sentences (a sentence
is coded or not), γ over spans (Mathet et al. 2015, pygamma-agreement, positional sporadic dissimilarity), missed gold
spans (a gold span with no sentence in any model span) and extra spans (a model span with no gold sentence). Only spans
about the main monk count. Each figure is the mean over the runs. Cost per run is from the token usage each request
recorded, at the list prices in PRICES, without caching: every input token at the full input price. Time per run is
the scripts' own timing, summed over the run's steps and codes.
Output: results/scores.json, and a table on the screen.

  python scripts/score.py
"""

import contextlib
import io
import json
import logging
import re
import statistics
import warnings
from pathlib import Path

logging.disable(logging.WARNING)
warnings.filterwarnings("ignore")
from pyannote.core import Segment  # noqa: E402
from pygamma_agreement import Continuum, PositionalSporadicDissimilarity  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
CODES = ("Scholarship", "Asceticism")
SPLITS = {s: (ROOT / "gsz/splits" / f"{s}.txt").read_text().split() for s in ("dev", "test")}
SPLITS["all"] = SPLITS["dev"] + SPLITS["test"]
TOKEN = re.compile(r"<seg [^>]*ana=\"([^\"]+)\"[^>]*>|</seg>|<anchor[^>]*/>|<[^>]+>|([^<])")

# US dollars per million tokens: input, output.
PRICES = {"jev-1.14.0": (0.042, 0.0), "claude-haiku-5-5": (0.10, 0.50), "gpt-6-luna": (0.10, 0.50),
          "claude-sonnet-5-5": (2.0, 10.0), "gpt-6.1-sol": (2.0, 10.0), "gpt-6.2-sol": (2.0, 10.0)}
WORKFLOWS = {"Jev 1.14": "span-detection/jev", "Claude Haiku 5.5, low": "llm-span-detection/claude-haiku-low",
             "GPT-6 Luna, low": "llm-span-detection/gpt-luna-low",
             "Claude Sonnet 5.5, low": "llm-span-detection/claude-sonnet-low",
             "GPT-6.1 Sol, low": "llm-span-detection/gpt-sol-6.1-low",
             "GPT-6.2 Sol, low": "llm-span-detection/gpt-sol-6.2-low"}


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sentence_count(bio):
    text = (ROOT / "gsz/plaintext" / f"{bio}.txt").read_text(encoding="utf-8").strip()
    return len([s for s in re.split(r"(?<=。)", text) if s])


def load_gold():
    """(bio, code) -> gold spans as 1-based (first, last) sentence numbers. A division anchor ends a sentence."""
    gold = {}
    for f in sorted((ROOT / "gsz/gold").glob("*.xml")):
        xml = f.read_text(encoding="utf-8")
        k, stack, spans = 1, [], []
        for m in TOKEN.finditer(xml[xml.index("<body>"):]):
            t = m.group(0)
            if t.startswith("<seg"):
                stack.append([m.group(1).split(), None, None])
            elif t == "</seg>":
                spans.append(tuple(stack.pop()))
            elif t.startswith("<anchor"):
                k += 1
            elif m.group(2):
                for s in stack:
                    s[1] = k if s[1] is None else s[1]
                    s[2] = k
                if m.group(2) == "。":
                    k += 1
        for c in CODES:
            gold[(f.stem, c)] = sorted((a, z) for codes, a, z in spans if f"#{c}" in codes)
    return gold


GOLD = load_gold()
SENTENCES = {b: sentence_count(b) for b in SPLITS["all"]}


def score(pred, code, bios):
    """pred: bio -> [(first, last)]. Returns κ, γ, missed gold spans, extra spans."""
    return score_codes({code: pred}, bios)


def score_codes(preds, bios):
    """preds: code -> (bio -> [(first, last)]). With more than one code, the codes are pooled: κ over (sentence, code)
    pairs, and γ with each code's biographies laid out on a stretch of their own. Returns κ, γ, missed, extra."""
    tp = fp = fn = n = missed = extra = 0
    continuum, offset = Continuum(), 0
    for code, pred, b in ((c, p, b) for c, p in preds.items() for b in bios):
        gold = GOLD[(b, code)]
        gs = {i for a, z in gold for i in range(a, z + 1)}
        ps = {i for a, z in pred.get(b, []) for i in range(a, z + 1)}
        tp, fp, fn, n = tp + len(gs & ps), fp + len(ps - gs), fn + len(gs - ps), n + SENTENCES[b]
        missed += sum(1 for a, z in gold if not gs & ps & set(range(a, z + 1)))
        extra += sum(1 for a, z in pred.get(b, []) if not gs & set(range(a, z + 1)))
        for a, z in gold:
            continuum.add("gold", Segment(offset + a - 1, offset + z), "span")
        for a, z in pred.get(b, []):
            continuum.add("model", Segment(offset + a - 1, offset + z), "span")
        offset += SENTENCES[b] + 5
    tn = n - tp - fp - fn
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / n ** 2
    with contextlib.redirect_stdout(io.StringIO()):
        gamma = continuum.compute_gamma(PositionalSporadicDissimilarity(delta_empty=1.0), precision_level=0.02).gamma
    return (po - pe) / (1 - pe), float(gamma), missed, extra


def spans(run, code):
    """The run's spans about the main monk, bio -> [(first, last)]. A span the LLM scripts flagged is kept when its
    sentence numbers are in the biography: one that overlaps the span before it, or whose id lacks its zeros (S72)."""
    pred = {}
    jev = (run / code / "spans.jsonl").exists()  # Jev: one file per code; the LLMs: one file, each span with its code
    for r in read_jsonl(run / code / "spans.jsonl" if jev else run / "spans.jsonl"):
        a, z = int(r["start"][1:]), int(r["end"][1:])
        if (jev or r["code"] == code) and r.get("main_monk", True) and 1 <= a <= z <= SENTENCES[r["bio"]]:
            pred.setdefault(r["bio"], []).append((a, z))
    return pred


def price(model):
    """Input and output prices of a model, from its id with any date suffix left out."""
    for name, p in PRICES.items():
        if model.startswith(name):
            return p
    raise KeyError(f"no price for {model}")


def usage(run):
    """A run's models, input and output tokens, cost without caching and seconds, both codes together.
    Seconds are the scripts' own timing (timing_*.jsonl), summed over the run's steps and codes."""
    models, inp, out, cost, seconds = set(), 0, 0, 0.0, 0.0
    for path in sorted(run.rglob("*.jsonl")):
        records = []
        if path.name.startswith("usage_"):  # Jev
            records = [(r["model"], r["usage"]["input_tokens"], r["usage"]["output_tokens"]) for r in read_jsonl(path)]
        elif path.name == "responses.jsonl":  # Claude, GPT: cached tokens counted as ordinary input
            for r in read_jsonl(path):
                u = r.get("usage") or {}
                records.append((r["model"], u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                                + u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0)))
        elif path.name.startswith("timing_"):
            seconds += sum(r["seconds"] for r in read_jsonl(path))
        for model, i, o in records:
            models.add(model)
            inp, out = inp + i, out + o
            cost += (i * price(model)[0] + o * price(model)[1]) / 1e6
    return {"models": sorted(models), "input_tokens": inp, "output_tokens": out, "cost": round(cost, 3),
            "seconds": round(seconds, 1)}


def main():
    table = {}
    for name, folder in WORKFLOWS.items():
        runs = sorted((RESULTS / folder / "all").glob("run-*"))
        if not runs:
            continue
        row = {"runs": len(runs)}
        for code in CODES:
            preds = [spans(r, code) for r in runs]
            for split, bios in SPLITS.items():
                s = [score(p, code, bios) for p in preds]
                row[f"{code}/{split}"] = {k: round(statistics.mean(x[i] for x in s), 3)
                                          for i, k in enumerate(("kappa", "gamma", "missed", "extra"))}
        for split, bios in SPLITS.items():
            s = [score_codes({c: spans(r, c) for c in CODES}, bios) for r in runs]
            row[f"both/{split}"] = {k: round(statistics.mean(x[i] for x in s), 3) for i, k in enumerate(("kappa", "gamma"))}
        detail = [usage(r) for r in runs]
        for k in ("cost", "seconds", "input_tokens", "output_tokens"):
            row[f"{k}_per_run"] = round(statistics.mean(d[k] for d in detail), 3)
        row["runs_detail"] = detail
        table[name] = row
    (RESULTS / "scores.json").write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")
    for split in ("dev", "test", "all"):
        print(f"\n{split}: both codes κ / γ; each code κ / γ (missed / extra); mean over runs")
        for name, row in table.items():
            cells = [f"{row[f'{c}/{split}']['kappa']:.3f} / {row[f'{c}/{split}']['gamma']:.3f} "
                     f"({row[f'{c}/{split}']['missed']:g} / {row[f'{c}/{split}']['extra']:g})" for c in CODES]
            both = row[f"both/{split}"]
            print(f"  {name:24} {both['kappa']:.3f} / {both['gamma']:.3f}   " + "   ".join(f"{c}: {x}" for c, x in zip(CODES, cells)) +
                  (f"   ${row['cost_per_run']:.3f}, {row['seconds_per_run']:.0f} s per run" if split == "all" else ""))


if __name__ == "__main__":
    main()
