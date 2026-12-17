# src/ref_loader.py
from __future__ import annotations
from pathlib import Path
from typing import Dict
import pandas as pd

# 語種コード → 出力ラベル
GOSHU_LABEL = {
    "和": "和語",
    "漢": "漢語",
    "外": "外来語",
}
def load_goshu_map(tsv_path: Path) -> Dict[str, str]:
    """
    BCCWJ 語種対応表（goshu_map_BCCWJ.csv）から
    語彙素(lemma) -> 語種（和語 / 漢語 / 外来語）を読み込む

    必須列:
      - 語彙素
      - 語種
    """
    # Excel 导出的 CSV 常见为 utf-8-sig
    df = pd.read_csv(tsv_path, sep="\t", encoding="utf-8-sig", usecols=["lemma", "wType"])

    required_cols = {"lemma", "wType"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(
            f"resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv 缺少必要列: {missing}，"
            f"当前列为: {list(df.columns)}"
        )

    goshu_map: Dict[str, str] = {}

    for lemma, goshu in df[["lemma", "wType"]].dropna().itertuples(index=False):
        goshu = str(goshu).strip()
        label = GOSHU_LABEL.get(goshu)
        if label:
            goshu_map[str(lemma)] = label
        # 其它（混・固・記号 等）自动忽略

    return goshu_map


def load_freq_rank_map(tsv_path: Path) -> Dict[str, int]:
    """
    BCCWJ_frequencylist_suw_ver1_0.tsv から
    freq_rank_map: lemma -> rank（1が最頻）
    を作る
    必須列: rank, lemma
    """
    tsv_path = Path(tsv_path)

    df = pd.read_csv(tsv_path, sep="\t", encoding="utf-8-sig", usecols=["lemma", "rank"])

    required = {"rank", "lemma"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"TSV 缺少必要列 {missing}，当前列：{list(df.columns)}")

    # 清洗：rank 转成数值，去掉空值
    df = df[["lemma", "rank"]].copy()
    df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
    df = df.dropna(subset=["lemma", "rank"])

    freq_rank_map: Dict[str, int] = {}
    for lemma, r in df.itertuples(index=False):
        lm = str(lemma).strip()
        rr = int(r)
        # 同一个 lemma 如果重复出现，保留最小rank（最频）
        if lm not in freq_rank_map or rr < freq_rank_map[lm]:
            freq_rank_map[lm] = rr

    return freq_rank_map