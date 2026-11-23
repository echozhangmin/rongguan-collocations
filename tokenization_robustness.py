"""Tokenization robustness check for the 冗官 collocation study.

Responds to the methodological concern that jieba (a modern-Chinese
segmenter) may drive the results: re-run the same collocation analysis
under two alternative tokenizations of the same corpus and compare.

  A. jieba + user dictionary (HMM off)   — the baseline run
  B. jiayan (甲言) CharHMMTokenizer       — a Classical-Chinese segmenter
  C. character n-grams (1-, 2-, 3-grams)  — no segmentation at all

For B and C the same find_collocates settings as the baseline are used
(target 冗官, symmetric windows ±5 and ±10, Fisher exact + BH-FDR,
logDice), with each juan as one unit (the Siku text is unpunctuated).
Outputs go to changbian/results/robustness/ and a combined comparison
table tokenization_robustness.csv.

Caveat for C: overlapping n-grams are not independent trials, so the
Fisher p-values are indicative only; 1-grams that are part of the target
(冗, 官) are excluded as self-echo.
"""
import re
import time
from pathlib import Path

import pandas as pd
from opencc import OpenCC
from qhchina.analytics.collocations import find_collocates

HERE = Path(__file__).parent
DATA = HERE / "changbian" / "data"
OUT = HERE / "changbian" / "results" / "robustness"
BASELINE = str(HERE / "changbian" / "results" / "collocates_w{}.csv")

TARGET = "冗官"
NOT_WORD = re.compile(r"[，、；：「」『』《》〈〉！？（）()〔〕\[\]—…·／/\s□]")
CJK = re.compile(r"[\u4e00-\u9fff]")

COLS = ["collocate", "obs_local", "exp_local", "obs_global",
        "p_value", "adjusted_p_value", "log_dice"]


def load_simplified():
    lines = (DATA / "changbian_main.txt").read_text(
        encoding="utf-8").split("\n")
    return [OpenCC("t2s").convert(l) for l in lines]


def jiayan_sentences(simp_lines):
    from jiayan import load_lm, CharHMMTokenizer
    lm = load_lm("/tmp/jiayan_extract/jiayan_models/jiayan.klm")
    tok = CharHMMTokenizer(lm)
    out = []
    for s in simp_lines:
        toks = [t for t in tok.tokenize(s) if not NOT_WORD.search(t)]
        out.append(toks)
    return out


def ngram_sentences(simp_lines):
    """Token stream = every 1-, 2-, and 3-character sequence."""
    out = []
    for s in simp_lines:
        chars = [c for c in s if CJK.match(c)]
        toks = []
        for i in range(len(chars)):
            for n in (1, 2, 3):
                if i + n <= len(chars):
                    toks.append("".join(chars[i:i + n]))
        out.append(toks)
    return out


def run(sentences, horizon):
    df = find_collocates(
        sentences, TARGET, method="window", horizon=horizon,
        measures=["log_likelihood", "log_dice"], correction="fdr_bh",
        max_sentence_length=None,
    )
    return df.sort_values("p_value")


def top10(df):
    d = df.sort_values("p_value").head(10)[
        ["collocate", "obs_local", "p_value", "adjusted_p_value", "log_dice"]]
    return d.reset_index(drop=True)


def main():
    OUT.mkdir(exist_ok=True)
    simp = load_simplified()
    print(f"loaded {len(simp)} juan")

    results = {}
    for name, builder in (("jiayan", jiayan_sentences),
                          ("ngram", ngram_sentences)):
        t0 = time.time()
        sentences = builder(simp)
        n_tok = sum(len(s) for s in sentences)
        print(f"{name}: {n_tok} tokens in {time.time()-t0:.0f}s")
        for h in (5, 10):
            df = run(sentences, h)
            df.to_csv(OUT / f"collocates_{name}_w{h}.csv",
                      index=False, encoding="utf-8-sig")
            if name == "ngram":  # drop self-echo of the target's characters
                df = df[~df["collocate"].isin({"冗", "官"})
                        & ~df["collocate"].str.contains(TARGET)]
            results[(name, h)] = top10(df)
            print(f"  {name} ±{h}: {len(df)} collocates")

    # comparison table: jieba baseline vs jiayan vs ngram, both windows
    rows = []
    for h in (5, 10):
        base = top10(pd.read_csv(BASELINE.format(h)))
        for rank in range(10):
            row = {"window": f"±{h}", "rank": rank + 1}
            for label, d in (("jieba", base),
                             ("jiayan", results[("jiayan", h)]),
                             ("ngram", results[("ngram", h)])):
                if rank < len(d):
                    r = d.iloc[rank]
                    row[f"{label}_collocate"] = r["collocate"]
                    row[f"{label}_obs"] = int(r["obs_local"])
                    row[f"{label}_adj_p"] = f"{r['adjusted_p_value']:.2e}"
            rows.append(row)
    cmp = pd.DataFrame(rows)
    cmp.to_csv(OUT / "tokenization_robustness.csv",
               index=False, encoding="utf-8-sig")
    print("\n=== top-10 by p-value, three tokenizations ===")
    print(cmp.to_string(index=False))


if __name__ == "__main__":
    main()
