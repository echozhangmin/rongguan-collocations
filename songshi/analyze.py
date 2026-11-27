"""Collocations of 冗官 in the Songshi (宋史), and cross-corpus comparison
with the Xu Zizhi tongjian changbian.

The Songshi edition is punctuated, so sentences are the unit (the
Changbian, unpunctuated, uses juan). Windows never cross unit boundaries;
the difference is documented in the README.

Outputs (results/):
  keyword_density.csv      keyword x juan counts, with category labels
  collocates_w5/w10.csv    冗官 collocations, same settings as Changbian
  cross_corpus_w5/w10.csv  compare_collocates(Changbian, Songshi)
"""
import json
import re
from pathlib import Path

import jieba
import pandas as pd
from opencc import OpenCC
from qhchina.analytics.collocations import compare_collocates, find_collocates

HERE = Path(__file__).parent
CB = HERE.parent / "changbian"
OUTDIR = HERE / "results"

TARGET = "冗官"
DENSITY_TERMS = ["冗官", "冗員", "冗兵", "冗費", "冗食", "濫官", "濫賞",
                 "省官", "任子", "僥倖", "磨勘"]

NOT_WORD = re.compile(r"[，、；：「」『』《》〈〉！？（）()〔〕\[\]—…·／/\s□]")
SENT_SPLIT = re.compile(r"[。！？]+")


def load():
    main = (HERE / "data" / "songshi_main.txt").read_text(
        encoding="utf-8").split("\n")
    manifest = json.loads((HERE / "data" / "manifest.json").read_text())
    meta = json.loads((HERE / "data" / "juan_meta.json").read_text())
    return main, manifest, meta


def build_sentences(main):
    """Restartable list of tokenized sentences (simplified, no punct)."""
    t2s = OpenCC("t2s")
    jieba.load_userdict(str(CB / "user_dict.txt"))
    sentences = []
    for juan_text in main:
        simp = t2s.convert(juan_text)
        for sent in SENT_SPLIT.split(simp):
            toks = [t for t in jieba.cut(sent, HMM=False)
                    if not NOT_WORD.search(t)]
            if toks:
                sentences.append(toks)
    return sentences


def cb_sentences():
    """Changbian tokenized juan (same as its own analyze.py)."""
    main = (CB / "data" / "changbian_main.txt").read_text(
        encoding="utf-8").split("\n")
    t2s = OpenCC("t2s")
    jieba.load_userdict(str(CB / "user_dict.txt"))
    sentences = []
    for juan_text in main:
        toks = [t for t in jieba.cut(t2s.convert(juan_text), HMM=False)
                if not NOT_WORD.search(t)]
        sentences.append(toks)
    return sentences


def run(sentences, horizon):
    df = find_collocates(
        sentences, TARGET, method="window", horizon=horizon,
        measures=["log_likelihood", "log_dice"], correction="fdr_bh",
    )
    return df.sort_values("p_value")


COLS = ["collocate", "obs_local", "exp_local", "obs_global", "p_value",
        "adjusted_p_value", "log_dice"]


def main():
    OUTDIR.mkdir(exist_ok=True)
    main, manifest, meta = load()

    dens = pd.DataFrame([
        {"卷": j, "类别": meta.get(j, ""), "年代": "",
         **{t: text.count(t) for t in DENSITY_TERMS}}
        for j, text in zip(manifest, main)
    ])
    dens["命中合计"] = dens[DENSITY_TERMS].sum(axis=1)
    dens.to_csv(OUTDIR / "keyword_density.csv",
                index=False, encoding="utf-8-sig")

    print("=== 宋史 keyword totals ===")
    print(dens[DENSITY_TERMS].sum().to_string())
    print("\n=== 冗官 hits by juan ===")
    hits = dens[dens["冗官"] > 0][["卷", "类别", "冗官"]]
    print(hits.to_string(index=False))

    sentences = build_sentences(main)
    print(f"\nsentences: {len(sentences)}, tokens: "
          f"{sum(len(s) for s in sentences)}")

    for h in (5, 10):
        df = run(sentences, h)
        df.to_csv(OUTDIR / f"collocates_w{h}.csv",
                  index=False, encoding="utf-8-sig")
        print(f"\n=== 宋史 冗官, window ±{h}: {len(df)} collocates ===")
        print(df.sort_values("p_value").head(12)[COLS].to_string(index=False))

    print("\nbuilding Changbian sentences for comparison ...")
    cb = cb_sentences()
    for h in (5, 10):
        cmp = compare_collocates(
            cb, sentences, TARGET, method="window", horizon=h, min_obs=2,
            max_sentence_length=None,  # Changbian units are whole juan
            measures=["log_likelihood", "log_dice"],
        )
        cmp.to_csv(OUTDIR / f"cross_corpus_w{h}.csv",
                   index=False, encoding="utf-8-sig")
        print(f"\n=== cross-corpus ±{h}: {len(cmp)} shared/changed ===")
        print(cmp.head(15).to_string(index=False))


if __name__ == "__main__":
    main()
