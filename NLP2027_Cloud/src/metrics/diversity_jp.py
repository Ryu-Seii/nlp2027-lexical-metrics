# src/metrics/diversity_jp.py
from __future__ import annotations
from typing import Dict, List, Optional
import math
from src.lexical_metrics import Token

LEMMA = lambda t: t.lemma
EPS = 1e-10


def _is_punct(tok) -> bool:
    return tok.pos.startswith("補助記号")


def _chunked(seq: List[Token], k: int) -> List[List[Token]]:
    return [seq[i:i+k] for i in range(0, len(seq), k) if len(seq[i:i+k]) == k]


def _ttr(seq: List[Token], key=LEMMA) -> float:
    if not seq:
        return 0.0
    N = len(seq)
    V = len(set(key(t) for t in seq))
    return V / N


# ---------- 多样性指标 ----------

def uber_index(seq: List[Token], key=LEMMA) -> float:
    """
    Uber 指標
    U = (lg N)^2 / (lg N − lg V)
    ※ lg は常用対数（底10）
    """
    N = len(seq)
    if N <= 1:
        return 0.0

    V = len(set(key(t) for t in seq))
    if V <= 1:
        return 0.0

    lgN = math.log10(N)
    lgV = math.log10(V)
    return (lgN * lgN) / ((lgN - lgV) + EPS)


def guiraud_index(seq: List[Token], key=LEMMA) -> float:
    """
    Guiraud 指標
    G = V / sqrt(N)
    ※ 短文（N < 50）でも安定して算出可能
    """
    N = len(seq)
    if N <= 1:
        return 0.0
    V = len(set(key(t) for t in seq))
    return V / math.sqrt(N)


def sttr_mean(seq: List[Token], window_size: int, key=LEMMA) -> float:
    chunks = _chunked(seq, window_size)
    if not chunks:
        return 0.0
    return sum(_ttr(c, key=key) for c in chunks) / len(chunks)


def sttr_sample(seq: List[Token], sample_size: int, key=LEMMA) -> float:
    return sttr_mean(seq, window_size=sample_size, key=key)


# ---------- 过滤 ----------

def _filter_by_shugo(tokens: List[Token], ref_map: Optional[dict], shugo: str) -> List:
    if ref_map is None:
        return []
    return [t for t in tokens if ref_map.get(t.lemma) == shugo]


def _filter_verbs(tokens: List[Token]) -> List:
    return [t for t in tokens if t.pos1 == "動詞"]


def _filter_nouns(tokens: List[Token]) -> List[Token]:
    return [t for t in tokens if t.pos1 == "名詞"]

def _filter_adjectives(tokens: List[Token]) -> List[Token]:
    # UniDic 里“形容詞-一般”通常 pos1 == "形容詞"
    return [t for t in tokens if t.pos1 == "形容詞"]

def _filter_adverbs(tokens: List[Token]) -> List[Token]:
    return [t for t in tokens if t.pos1 == "副詞"]

def _filter_modifiers(tokens: List[Token], include_keiyodoshi: bool = False) -> List[Token]:
    """
    修飾語（默认）：形容詞 + 副詞 
    可选：include_keiyodoshi=True 时，把形状詞（形容動詞相当）也算入
    """
    pos_set = {"形容詞", "副詞"}
    if include_keiyodoshi:
        pos_set.add("形状詞")
    return [t for t in tokens if t.pos1 in pos_set]


# ---------- 主函数 ----------

def compute_diversity(
    tokens: List[Token],
    shugo_map: Optional[dict] = None
) -> Dict[str, float]:
    """
    語彙多様性 指標
    - Uber
    - Guiraud
    - STTR / STTR_ST
    """
    toks = [t for t in tokens if not _is_punct(t)]

    wago = _filter_by_shugo(toks, shugo_map, "和語")
    kango = _filter_by_shugo(toks, shugo_map, "漢語")
    #gairaigo = _filter_by_shugo(toks, shugo_map, "外来語")
    verbs = _filter_verbs(toks)
    nouns = _filter_nouns(toks)
    adjs = _filter_adjectives(toks)
    advs = _filter_adverbs(toks)
    modifiers = _filter_modifiers(toks, include_keiyodoshi=False)

    out = {}

    # ---------- Uber ----------
    out["Uber"] = uber_index(toks)
    out["和語Uber"] = uber_index(wago) if wago else 0.0
    out["漢語Uber"] = uber_index(kango) if kango else 0.0
    #out["外来語Uber"] = uber_index(gairaigo) if gairaigo else 0.0
    out["動詞Uber"] = uber_index(verbs) if verbs else 0.0
    out["名詞Uber"] = uber_index(nouns) if nouns else 0.0
    out["形容詞Uber"] = uber_index(adjs) if adjs else 0.0
    out["副詞Uber"] = uber_index(advs) if advs else 0.0
    out["修飾語Uber"] = uber_index(modifiers) if modifiers else 0.0

    # ---------- Guiraud ----------
    out["Guiraud"] = guiraud_index(toks)
    out["和語Guiraud"] = guiraud_index(wago) if wago else 0.0
    out["漢語Guiraud"] = guiraud_index(kango) if kango else 0.0
    #out["外来語Guiraud"] = guiraud_index(gairaigo) if gairaigo else 0.0
    out["動詞Guiraud"] = guiraud_index(verbs) if verbs else 0.0
    out["名詞Guiraud"] = guiraud_index(nouns) if nouns else 0.0
    out["形容詞Guiraud"] = guiraud_index(adjs) if adjs else 0.0
    out["副詞Guiraud"] = guiraud_index(advs) if advs else 0.0
    out["修飾語Guiraud"] = guiraud_index(modifiers) if modifiers else 0.0

    # ---------- STTR ----------
    out["STTR"] = sttr_mean(toks, 300)
    out["和語STTR"] = sttr_mean(wago, 100) if wago else 0.0
    out["漢語STTR"] = sttr_mean(kango, 100) if kango else 0.0
    #out["外来語STTR"] = sttr_mean(gairaigo, 10) if gairaigo else 0.0
    out["動詞STTR"] = sttr_mean(verbs, 50) if verbs else 0.0
    out["名詞STTR"] = sttr_mean(nouns, 100) if nouns else 0.0
    out["形容詞STTR"] = sttr_mean(adjs, 40) if adjs else 0.0
    out["副詞STTR"] = sttr_mean(advs, 40) if advs else 0.0
    out["修飾語STTR"] = sttr_mean(modifiers, 60) if modifiers else 0.0

    # ---------- STTR_ST ----------
    out["STTR_ST"] = sttr_sample(toks, 50)
    out["和語STTR_ST"] = sttr_sample(wago, 20) if wago else 0.0
    out["漢語STTR_ST"] = sttr_sample(kango, 10) if kango else 0.0
    #out["外来語STTR_ST"] = sttr_sample(gairaigo, 5) if gairaigo else 0.0
    out["動詞STTR_ST"] = sttr_sample(verbs, 10) if verbs else 0.0
    out["名詞STTR_ST"] = sttr_sample(nouns, 20) if nouns else 0.0
    out["形容詞STTR_ST"] = sttr_sample(adjs, 10) if adjs else 0.0
    out["副詞STTR_ST"] = sttr_sample(advs, 10) if advs else 0.0
    out["修飾語STTR_ST"] = sttr_sample(modifiers, 15) if modifiers else 0.0

    return out

#验证跑代码
if __name__ == "__main__":
    from pathlib import Path
    import pandas as pd
    from src.ref_loader import load_goshu_map
    GOSHU_CSV = Path("resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv")
    shugo_map = load_goshu_map(GOSHU_CSV)
    from src.lexical_metrics import build_tagger, tokenize

    # 路径设置
    INPUT_DIR = Path("data/input/B-JAS_cleaned")

    MECABRC = Path("resources/mecab/mecabrc")
    # 构建 MeCab
    tagger = build_tagger(MECABRC)

    # 只取前 5 个文件（按文件名排序，保证可复现）
    files = sorted(INPUT_DIR.glob("*.txt"))[:5]

    rows = []

    for fp in files:
        text = fp.read_text(encoding="utf-8")
        tokens = tokenize(text, tagger)

        result = compute_diversity(tokens, shugo_map=shugo_map)
        result["file_name"] = fp.name

        rows.append(result)

    df = pd.DataFrame(rows)

    print("✅ 密度测试完成（前5个文件）")
    print(df)