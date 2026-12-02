# adho2027-gszqc

Data, code and results for **span detection with a decision model** in Buddhist biographies. A workflow built on the decision model Jev finds the passages (spans) that show two codes, **Scholarship** and **Asceticism**, in the biographies of Huijiao's *Gaoseng zhuan* (GSZ, 高僧傳; T 2059). It is compared with five generative models given the same definitions, and all six are scored against a manual coding of the same biographies.

The manual coding here is an excerpt from a larger, exhaustive manual coding of the 227 GSZ biographies of Chinese monks with 54 codes and 70 subcodes: it gives only the Scholarship and Asceticism spans, without subcodes. Sangyop Lee carried out the original coding; the full dataset is being prepared for publication with 김지현, 유용식 and 안은혜.

## Contents

| Folder | What it holds |
| --- | --- |
| `gsz/plaintext/` | the 227 GSZ biographies, one text file each |
| `gsz/gold/` | the same biographies in TEI, with the manual Scholarship and Asceticism coding |
| `gsz/splits/` | `dev.txt` (144 biographies) and `test.txt` (83) |
| `sources/` | the CBETA files the text and its punctuation come from, with their headers |
| `definitions/` | the definitions the workflows read |
| `workflows/span-detection/` | Jev: long quoted documents set aside, the biography cut into narrative units, each unit classified |
| `workflows/llm-span-detection/` | Claude and GPT: the spans of both codes in one answer |
| `scripts/` | the commands that made the runs, and the scoring |
| `results/` | the outputs of the runs, with their scores, costs and times in `results/README.md` |

## Data

A biography's sentences are the stretches of its text that end in 。, the only punctuation mark in the texts, numbered S001, S002, … in text order. Every workflow and every result refers to sentences by these ids, so all of them read `plaintext/` and split it the same way. File names give the fascicle, the number of the biography in it and the monk's name (`07_23_釋道溫`); the name is the main monk the codes are about.

`gsz/gold/` marks each coded passage with `<seg ana="#Scholarship">`, `<seg ana="#Asceticism">` or both; the pointers resolve to the categories declared in each file's header. Span ids follow `s1qc-12_27-s001`, numbered within each biography. The coding records explicit evidence about the main monk outside long quoted documents; subcodes and inferred codes are not included. Where a span boundary falls inside a sentence, `<anchor type="division" resp="#SLee"/>` marks it; the text of every gold file, with each anchor written as 。, is the text of its plaintext file.

| | Biographies | Sentences | Scholarship spans | Asceticism spans |
| --- | --- | --- | --- | --- |
| dev | 144 | 8,404 | 301 | 70 |
| test | 83 | 4,430 | 163 | 37 |
| all | 227 | 12,834 | 464 | 107 |

The two splits divide the GSZ biographies: **dev** is the set on which the workflows' wording and cutoffs were chosen; **test** is kept back for a final check of the chosen workflows on biographies they were not tuned on.

The text is the Taishō reading as CBETA encodes it, with CBETA's own emendations reverted, and with characters in their normalized form where one exists, else as the Unicode character, else in CBETA's composition notation. It is from CBETA T50n2059.xml (2026-07-08); its punctuation is the Taishō's 。, as in CBETA's releases before its new punctuation (2020), the last of which is included as `sources/T50n2059_2019Q3.xml`. Both files are in `sources/` (see Source and terms). Biographies of foreign monks are left out but keep their numbers, so some numbers are missing (all of fascicle 2).

## Definitions

| File | What it defines | Read by |
| --- | --- | --- |
| `scholarship.txt`, `asceticism.txt` | the two codes | both workflows |
| `span.txt` | where a span begins and ends: one narrative unit, with its core, setup and consequences | both workflows |
| `quotation.txt` | what counts as a long quoted document, which belongs to no span | both workflows |

Both workflows ask whether a passage is about the main monk in their own wording: Jev in its main-monk question (`workflows/span-detection/classify.py`), the generative models in their task (`workflows/llm-span-detection/task.txt`).

## Workflows

Both run on the dev biographies (`--split dev`, the default), the test biographies (`--split test`) or all of them (`--split all`), and find both codes at once.

| Workflow | Model | Returns |
| --- | --- | --- |
| span detection | Jev 1.14 (`jev-1.14.0`) | a probability for every question, and the spans those give at the cutoffs |
| LLM span detection | GPT-6 Luna (`gpt-6-luna`), GPT-6.1 Sol (`gpt-6.1-sol`), GPT-6.2 Sol (`gpt-6.2-sol`), Claude Haiku 5.5 (`claude-haiku-5-5`) or Claude Sonnet 5.5 (`claude-sonnet-5-5`), effort `low` | spans |

**Span detection (Jev).** Jev answers typed questions about a state; a yes/no question returns the probability of yes. The workflow has three steps, each its own script, and every request holds the biography with numbered sentences.

1. `quotes.py` asks, for every sentence, whether it is inside a long quoted document, as `quotation.txt` defines one. Sentences at 0.5 or above are set aside.
2. `units.py` asks, for every sentence from the second on, whether it continues the narrative unit of the sentence before, as `span.txt` defines a unit. The biography is cut where the probability is below 0.75. The answers serve both codes.
3. `classify.py` asks about every piece the cut leaves, quoted sentences taken out, three questions in one request with both codes' definitions: does it describe Scholarship, does it describe Asceticism, and is the main monk the person it is about? A piece is kept for a code when its code question reaches the code's cutoff (Scholarship 0.8, Asceticism 0.7) and the main-monk question 0.5. Kept pieces of a code that follow one another are joined when step 2 scored the boundary between them at 0.65 or above.

The cutoffs are in `workflows/span-detection/common.py`; they were chosen on dev (`results/README.md`). Because every probability is stored, other cutoffs can be applied to a run without asking again. A request covers at most 200 sentences of a biography and 200 questions, with 40 more sentences on each side and the first sentence, so that long biographies fit; a request over Jev's token limit is halved.

**LLM span detection.** One request per biography, with the task (`task.txt`), the four definitions, the main monk's name and the biography, one sentence per line with its id. The model returns every span of both codes, each with its code, its first and last sentence id, and whether it is about the main monk; the answer is constrained to a JSON schema. Claude requests to Sonnet name server-side fallbacks for a declined request; none was declined in these runs.

## Running

```sh
pip install -r requirements.txt
export TYPESAFE_API_KEY=...    # Jev
export ANTHROPIC_API_KEY=...   # Claude
export OPENAI_API_KEY=...      # GPT

bash scripts/run_calibration.sh   # Jev on dev: two runs, step 3 at four cuts
bash scripts/run_jev.sh           # Jev on all 227 biographies: three runs
bash scripts/run_llm.sh           # the five generative models on all 227 biographies: three runs each
python scripts/score.py           # scores, cost and time of every run: results/scores.json
```

Or one step at a time, from its folder:

```sh
cd workflows/span-detection
R=../../results/span-detection/jev/dev/run-1
python quotes.py $R && python units.py $R && python classify.py $R

cd ../llm-span-detection
python claude.py ../../results/llm-span-detection/claude-sonnet-low/dev/run-1 --model claude-sonnet-5-5
python gpt.py ../../results/llm-span-detection/gpt-sol-6.1-low/dev/run-1 --model gpt-6.1-sol
```

Every script writes its token usage (`usage_*.jsonl` for Jev, `responses.jsonl` for the LLMs) and its wall-clock time (`timing_*.jsonl`) next to its output.

## Results

`results/span-detection/jev/calibration/` holds the calibration runs on dev; `results/span-detection/jev/all/` and `results/llm-span-detection/<model>/all/` hold three runs of each workflow on all 227 biographies. `results/README.md` gives their scores against the manual coding on dev, test and all biographies, with cost and time per run.

Both codes together, κ / γ (mean of three runs). The definitions and Jev's cutoffs were chosen on dev; test was scored once.

| Workflow | Dev (144) κ / γ | Test (83) κ / γ | All (227) κ / γ | Cost per run (no caching) |
| --- | --- | --- | --- | --- |
| Jev 1.14 | 0.789 / 0.840 | 0.750 / 0.836 | 0.777 / 0.838 | $0.210 |
| GPT-6 Luna, low | 0.752 / 0.820 | 0.744 / 0.799 | 0.750 / 0.811 | $0.125 |
| GPT-6.1 Sol, low | 0.778 / 0.838 | 0.735 / 0.817 | 0.765 / 0.829 | $1.994 |
| GPT-6.2 Sol, low | 0.779 / 0.837 | 0.680 / 0.788 | 0.747 / 0.819 | $1.754 |
| Claude Haiku 5.5, low | 0.718 / 0.784 | 0.710 / 0.773 | 0.715 / 0.779 | $0.192 |
| Claude Sonnet 5.5, low | 0.768 / 0.802 | 0.716 / 0.747 | 0.751 / 0.781 | $2.376 |

## Source and terms

The GSZ text comes from the CBETA Chinese Electronic Tripitaka Collection (財團法人佛教電子佛典基金會), CBETA XML P5 (https://github.com/cbeta-org/xml-p5):

- T50n2059 高僧傳, version 2026-07-08 14:32:21 +0800: `sources/T50n2059.xml`
- T50n2059 高僧傳, CBETA 2019 Q3, version 2019-09-12 02:11:51 +0800, the last release with the Taishō punctuation: `sources/T50n2059_2019Q3.xml`

The files are included unchanged, with their headers intact, which state: "Available for non-commercial use when distributed with this header intact." As CBETA's terms (https://www.cbeta.org/copyright) require, their statement is reproduced here unchanged:

> 一、 CBETA 電子佛典資料庫（以下簡稱本資料庫）使用說明
> 非營利使用：本資料庫之使用限定於個人或團體非營利性用途。
> 再傳播規範：將本資料庫以網路、光碟或其它媒體再傳播、節錄引用及再加工發行時，以不改變實質內容為原則，並需於成品附上本說明及版本資訊，以利使用者查詢相關修訂資訊。
> 錯誤回報：若發現本資料庫中任何錯誤之處，請與本會聯絡。
> 免責聲明：若因使用本資料庫所產生之任何損害，本會一概不負任何責任。
> 核心授權：除下方「二、底本來源與授權分類」中特別註明不適用之文獻外，本資料庫未特別說明處皆採用「Creative Commons 姓名標示-非商業性-相同方式分享 4.0 國際授權條款」釋出。

## Acknowledgements

The workflow scripts, the preparation of the texts from CBETA and the documentation were written with Claude Code (Anthropic), under the direction of Sangyop Lee.

## Licence

Everything in this release, the code included, is under CC BY-NC-SA 4.0 (`LICENSE`). The texts come from CBETA and are used under CBETA's terms for non-commercial use (see Source and terms).
