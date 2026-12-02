"""Step 1: which sentences are inside a long quoted document?

For every sentence, one Noul question: is it inside a long quoted document, as `quotation_definition` (in the state,
with the biography) defines one? The answers serve every code. Sentences at or above common.QUOTE_CUTOFF are left out
before step 2 forms units, so no span runs into a quoted document. Output: quotes.jsonl, one record per sentence with
the probability that it is quoted, and usage_quotes.jsonl.

  python quotes.py ../../results/span-detection/jev/dev/run-1
"""

from typesafe_sdk import Noul, NoulCriteria

from common import arguments, ask, client, definition, parse, selected, sentence_id, sentences, write_jsonl, write_usage

CRITERIA = NoulCriteria(
    true="Inside a long quoted document, as `quotation_definition` defines one.",
    false=("Not inside one, as `quotation_definition` describes: the narrator's own text, the sentence that introduces "
           "a document, the narrator's remarks about it, spoken words, a short excerpt or a cited line."))


def question(sid):
    return Noul(instructions=f"Is sentence {sid} of `biography` inside a long quoted document?", criteria=CRITERIA)


def run(bio, ts, args):
    sents = sentences(bio)
    ids = [sentence_id(i) for i in range(len(sents))]
    state = {"quotation_definition": definition("quotation")}
    answers = ask(ts, bio, state, sents, [(sid, i, i) for i, sid in enumerate(ids)], {sid: question(sid) for sid in ids}, args)
    return [{"bio": bio, "sentence": sid, "p_quote": answers[sid].noul} for sid in ids]


def main():
    args = parse(arguments(__doc__.splitlines()[0]))
    records = []
    with client() as ts:
        for bio in selected(args):
            records += run(bio, ts, args)
            print(bio, len(sentences(bio)), "sentences", flush=True)
    write_jsonl(args.run_dir / "quotes.jsonl", records)
    write_usage(args.run_dir, "quotes")


if __name__ == "__main__":
    main()
