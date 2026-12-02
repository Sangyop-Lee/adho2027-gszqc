"""Step 3: which units describe Scholarship or Asceticism, about the main monk? Then join weakly cut units.

The biography is cut into units where step 2's probability of continuing is below --cut, and the sentences step 1 found
quoted are taken out, which can split a unit. One request per biography asks about every piece; its state holds both
codes' definitions, the main monk's name and the biography. Each piece gets three Noul questions: does it describe
Scholarship, does it describe Asceticism, and is the main monk the person it is about? A piece is kept for a code when
its code question and the main-monk question reach their cutoffs (common.CODES, common.MAIN_CUTOFF). Kept pieces of a
code that follow one another are joined when step 2 scored the boundary between them at or above the code's join cutoff.
Steps 1 and 2's outputs are read from <run_dir>, or from --inputs. Output in <run_dir>/<code>/ for each code:
units.jsonl (every piece with its probabilities) and spans.jsonl (the spans); usage_classify.jsonl in <run_dir>.

  python classify.py ../../results/span-detection/jev/all/run-1 --split all
"""

from pathlib import Path

from typesafe_sdk import Noul, NoulCriteria

from common import (CODES, CUT, MAIN_CUTOFF, QUOTE_CUTOFF, arguments, ask, client, definition, main_monk, parse,
                    read_jsonl, selected, sentence_id, sentences, short_name, write_jsonl, write_usage)


LABEL = {"Scholarship": "s", "Asceticism": "a"}  # question keys: <first>-<last>-s, -a, and -m for the main monk


def where(start, end):
    return f"sentence {start}" if start == end else f"sentences {start} to {end}"


def code_question(start, end, code):
    return Noul(
        instructions=(f"Read the passage in {where(start, end)} of `biography` in the context of the whole biography. "
                      f"Does the passage describe {code} as defined in `{code.lower()}_definition`?"),
        criteria=NoulCriteria(true=f"The passage describes {code} as defined",
                              false=f"The passage does not describe {code}"))


def main_monk_question(start, end, name):
    return Noul(
        instructions=(
            f"In the passage in {where(start, end)} of `biography`, is `main_monk` the person the passage is about? "
            f"`main_monk` is the subject of the biography, named in full in its first sentence; after that, the text "
            f"usually calls him by the last character of his name alone ({short_name(name)} for {name}). "
            f"A passage that tells what others said of him or how they responded to him is about him. A passage that "
            f"tells what someone else did or was (a disciple, a teacher, a layman, a ruler, another monk), mentioning "
            f"him only in passing, is about that other person. A passage that introduces another person (a disciple, "
            f"a contemporary monk, a layman) and goes on to tell that person's learning, character or career is that "
            f"person's own account, even when it says he studied under `main_monk` or followed his work."),
        criteria=NoulCriteria(
            true="The passage is about `main_monk`: what he did or was, or how others saw him or responded to him",
            false="The passage is about someone else"))


def pieces(n, p_continue, quoted, cut):
    """1-based (first, last) of each piece: units cut where p_continue < cut, with quoted sentences taken out."""
    out, run = [], []
    for i in range(1, n + 1):
        if i in quoted or (run and p_continue.get(i, 1.0) < cut):
            if run:
                out.append((run[0], run[-1]))
            run = []
        if i not in quoted:
            run.append(i)
    if run:
        out.append((run[0], run[-1]))
    return out


def join(kept, p_continue, cutoff):
    """Joins kept pieces that follow one another when the boundary scored at or above cutoff."""
    out = []
    for a, b in kept:
        if out and a == out[-1][1] + 1 and p_continue.get(a, 0.0) >= cutoff:
            out[-1] = (out[-1][0], b, True)
        else:
            out.append((a, b, False))
    return out


def run(bio, ts, args, p_continue, quoted):
    """Units and spans of each code: {code: (units, spans)}."""
    sents, name = sentences(bio), main_monk(bio)
    state = {f"{code.lower()}_definition": definition(code.lower()) for code in CODES}
    state["main_monk"] = name
    ps = pieces(len(sents), p_continue, quoted, args.cut)
    questions, items = {}, []
    for a, b in ps:
        k, sa, sb = f"{a}-{b}", sentence_id(a - 1), sentence_id(b - 1)
        for code in CODES:
            questions[f"{k}-{LABEL[code]}"] = code_question(sa, sb, code)
        questions[k + "-m"] = main_monk_question(sa, sb, name)
        items += [(f"{k}-{x}", a - 1, b - 1) for x in (*LABEL.values(), "m")]
    got = ask(ts, bio, state, sents, items, questions, args) if ps else {}
    out = {}
    for code, cutoffs in CODES.items():
        units = [{"bio": bio, "start": sentence_id(a - 1), "end": sentence_id(b - 1),
                  "p_code": got[f"{a}-{b}-{LABEL[code]}"].noul, "p_main_monk": got[f"{a}-{b}-m"].noul} for a, b in ps]
        for u in units:
            u["kept"] = u["p_code"] >= cutoffs["threshold"] and u["p_main_monk"] >= MAIN_CUTOFF
        kept = [(int(u["start"][1:]), int(u["end"][1:])) for u in units if u["kept"]]
        spans = [{"bio": bio, "start": sentence_id(a - 1), "end": sentence_id(b - 1), "joined": j}
                 for a, b, j in join(kept, p_continue, cutoffs["join"])]
        out[code] = (units, spans)
    return out


def main():
    p = arguments(__doc__.splitlines()[0])
    p.add_argument("--cut", type=float, default=CUT, help=f"cut where p_continue is below this (default {CUT})")
    p.add_argument("--inputs", type=Path, help="folder holding quotes.jsonl and units.jsonl (default: run_dir)")
    args = parse(p)
    cont, quoted = {}, {}
    inputs = args.inputs or args.run_dir
    for r in read_jsonl(inputs / "units.jsonl"):
        cont.setdefault(r["bio"], {})[int(r["sentence"][1:])] = r["p_continue"]
    for r in read_jsonl(inputs / "quotes.jsonl"):
        if r["p_quote"] >= QUOTE_CUTOFF:
            quoted.setdefault(r["bio"], set()).add(int(r["sentence"][1:]))
    results = {code: ([], []) for code in CODES}
    with client() as ts:
        for bio in selected(args):
            for code, (units, spans) in run(bio, ts, args, cont.get(bio, {}), quoted.get(bio, set())).items():
                results[code][0].extend(units)
                results[code][1].extend(spans)
            print(bio, flush=True)
    for code, (units, spans) in results.items():
        write_jsonl(args.run_dir / code / "units.jsonl", units)
        write_jsonl(args.run_dir / code / "spans.jsonl", spans)
    write_usage(args.run_dir, "classify")


if __name__ == "__main__":
    main()
