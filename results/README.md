# Results

Every figure below comes from `scripts/score.py`, which reads the run folders and the manual coding in `gsz/gold/` and writes `scores.json`.

## How the runs are scored

- **κ**: Cohen's kappa over sentences: each sentence is coded or not, in the manual coding and in the run.
- **γ**: Mathet et al.'s gamma over spans (`pygamma-agreement`, positional sporadic dissimilarity): it aligns the run's spans with the manual spans and charges for boundaries that differ, spans with no counterpart and spans that are split or merged.
- **Missed**: a gold span with no sentence in any span of the run.
- **Extra**: a span of the run with no gold sentence.
- **Both codes**: κ over (sentence, code) pairs, and γ with each code's biographies laid out on a stretch of their own.

Only spans about the main monk count. A span the LLM scripts flagged (it overlaps the previous span of its code, or its id lacks its zeros, as S72) is counted when its sentence numbers are in the biography; such spans are rare (0–6 per run). Each figure is the mean of three runs.

**Cost** is from the token usage every request recorded, at list prices in US dollars per million tokens: Jev $0.042 input, output free; Claude Haiku 5.5 and GPT-6 Luna $0.10 input, $0.50 output; Claude Sonnet 5.5, GPT-6.1 Sol and GPT-6.2 Sol $2 input, $10 output. It is the cost **without caching**: every input token at the full input price, whatever the provider's prompt cache saved. That cost does not depend on how the requests were timed (Jev has no caching). **Time** is the scripts' own wall-clock timing, summed over a run's steps; the LLM scripts send six biographies at once.

## All workflows, both codes together

| Workflow | Dev (144) κ / γ | Test (83) κ / γ | All (227) κ / γ | Cost per run | Time per run |
| --- | --- | --- | --- | --- | --- |
| Jev 1.14 | 0.789 / 0.840 | 0.750 / 0.836 | 0.777 / 0.838 | $0.210 | 122 s |
| Claude Haiku 5.5, low | 0.718 / 0.784 | 0.710 / 0.773 | 0.715 / 0.779 | $0.192 | 167 s |
| GPT-6 Luna, low | 0.752 / 0.820 | 0.744 / 0.799 | 0.750 / 0.811 | $0.125 | 154 s |
| Claude Sonnet 5.5, low | 0.768 / 0.802 | 0.716 / 0.747 | 0.751 / 0.781 | $2.376 | 52 s |
| GPT-6.1 Sol, low | 0.778 / 0.838 | 0.735 / 0.817 | 0.765 / 0.829 | $1.994 | 273 s |
| GPT-6.2 Sol, low | 0.779 / 0.837 | 0.680 / 0.788 | 0.747 / 0.819 | $1.754 | 102 s |

## By code

κ / γ (missed / extra spans). Gold spans: Scholarship 301 on dev, 163 on test, 464 in all; Asceticism 70, 37 and 107.

**Test**

| Workflow | Scholarship | Asceticism |
| --- | --- | --- |
| Jev 1.14 | 0.767 / 0.830 (7.7 / 18.0) | 0.629 / 0.834 (3.0 / 5.7) |
| Claude Haiku 5.5, low | 0.692 / 0.753 (4.0 / 46.7) | 0.722 / 0.813 (1.3 / 7.0) |
| GPT-6 Luna, low | 0.738 / 0.784 (4.7 / 38.7) | 0.707 / 0.828 (2.0 / 5.0) |
| Claude Sonnet 5.5, low | 0.684 / 0.714 (3.0 / 62.3) | 0.789 / 0.843 (0.7 / 8.3) |
| GPT-6.1 Sol, low | 0.701 / 0.794 (1.0 / 40.7) | 0.823 / 0.883 (0.7 / 3.0) |
| GPT-6.2 Sol, low | 0.644 / 0.768 (1.0 / 50.3) | 0.753 / 0.836 (0 / 10.3) |

**Dev**

| Workflow | Scholarship | Asceticism |
| --- | --- | --- |
| Jev 1.14 | 0.790 / 0.811 (26.0 / 20.0) | 0.696 / 0.900 (4.3 / 5.0) |
| Claude Haiku 5.5, low | 0.717 / 0.754 (7.7 / 47.7) | 0.567 / 0.830 (1.3 / 16.3) |
| GPT-6 Luna, low | 0.739 / 0.793 (6.0 / 48.0) | 0.707 / 0.876 (1.0 / 10.7) |
| Claude Sonnet 5.5, low | 0.760 / 0.769 (6.7 / 63.7) | 0.664 / 0.866 (0 / 10.7) |
| GPT-6.1 Sol, low | 0.753 / 0.798 (2.3 / 60.0) | 0.809 / 0.942 (0 / 3.3) |
| GPT-6.2 Sol, low | 0.776 / 0.813 (1.0 / 58.0) | 0.686 / 0.881 (0 / 12.7) |

**All 227 biographies**

| Workflow | Scholarship | Asceticism |
| --- | --- | --- |
| Jev 1.14 | 0.783 / 0.818 (33.7 / 38.0) | 0.671 / 0.876 (7.3 / 10.7) |
| Claude Haiku 5.5, low | 0.709 / 0.753 (11.7 / 94.3) | 0.628 / 0.824 (2.7 / 23.3) |
| GPT-6 Luna, low | 0.739 / 0.790 (10.7 / 86.7) | 0.706 / 0.860 (3.0 / 15.7) |
| Claude Sonnet 5.5, low | 0.736 / 0.747 (9.7 / 126.0) | 0.715 / 0.858 (0.7 / 19.0) |
| GPT-6.1 Sol, low | 0.737 / 0.795 (3.3 / 100.7) | 0.813 / 0.921 (0.7 / 6.3) |
| GPT-6.2 Sol, low | 0.733 / 0.796 (2.0 / 108.3) | 0.711 / 0.865 (0 / 23.0) |

## Tokens per run

| Workflow | Input tokens | Output tokens |
| --- | --- | --- |
| Jev 1.14 | 5.01M | 0.67M (free) |
| Claude Haiku 5.5, low | 1.04M | 175k |
| GPT-6 Luna, low | 0.73M | 104k |
| Claude Sonnet 5.5, low | 1.04M | 29k |
| GPT-6.1 Sol, low | 0.73M | 53k |
| GPT-6.2 Sol, low | 0.74M | 27k |

The two Claude models read the same requests, as do the GPT models; Claude's tokenizer counts the same text as more tokens.

## Jev calibration (dev)

`span-detection/jev/calibration/run-1` and `run-2` ran steps 1 and 2 on dev once each, and step 3 at four cuts (`cut0.65` … `cut0.8`). The code and join cutoffs were then applied to the stored probabilities. Both codes together, with the chosen code cutoffs:

| Cut | κ / γ |
| --- | --- |
| 0.65 | 0.769 / 0.830 |
| 0.7 | 0.784 / 0.839 |
| **0.75** | **0.785 / 0.845** |
| 0.8 | 0.774 / 0.847 |

At cut 0.75, join 0.65, κ / γ (missed / extra):

| Code cutoff | Scholarship | Asceticism |
| --- | --- | --- |
| 0.65 | | 0.672 / 0.886 (3.5 / 8.0) |
| 0.7 | | **0.694 / 0.901 (4.0 / 5.0)** |
| 0.75 | 0.775 / 0.805 (21.0 / 25.0) | 0.714 / 0.904 (5.5 / 3.5) |
| 0.8 | **0.784 / 0.816 (26.0 / 18.0)** | 0.633 / 0.872 (10.5 / 3.0) |
| 0.85 | 0.791 / 0.807 (37.0 / 13.5) | |

The chosen cutoffs (bold) balance κ, γ and missed spans: for Asceticism, 0.75 gains a little κ by missing more gold spans. Joining kept pieces raises γ; a join cutoff between 0.55 and 0.7 makes little difference.
