# src/metrics/compositionality_jp.py
from __future__ import annotations
from typing import Dict, List, Optional, Callable


def _is_punct(tok) -> bool:
    return tok.pos.startswith("補助記号")


def _filter_verbs(tokens: List) -> List:
    return [t for t in tokens if t.pos1 == "動詞"]
def _filter_nouns(tokens: List) -> List:
    return [t for t in tokens if t.pos1 == "名詞"]

def _filter_adjectives(tokens: List) -> List:
    return [t for t in tokens if t.pos1 == "形容詞"]

def _filter_adverbs(tokens: List) -> List:
    return [t for t in tokens if t.pos1 == "副詞"]

def _filter_modifiers(tokens: List, include_keiyodoshi: bool = False) -> List:
    """
    修飾語（默认）：形容詞 + 副詞 
    include_keiyodoshi=True の場合：形状詞（形容動詞相当）も含める
    """
    pos_set = {"形容詞", "副詞"}
    if include_keiyodoshi:
        pos_set.add("形状詞")
    return [t for t in tokens if t.pos1 in pos_set]


def _filter_by_shugo(tokens: List, shugo_map: Optional[dict], shugo: str) -> List:
    if shugo_map is None:
        return []
    return [t for t in tokens if shugo_map.get(t.lemma) == shugo]


def _mean(nums: List[int]) -> float:
    return (sum(nums) / len(nums)) if nums else 0.0


def _get_reading(tok) -> str:
    """
    Token の読み（仮名）を安全に取得
    - あなたの Token 実装次第で reading / pron / yomi など名称が揺れる可能性があるため吸収する
    """
    # まずは一般的に使いそうな名前を順に試す
    for attr in ("reading", "pron", "yomi"):
        if hasattr(tok, attr):
            val = getattr(tok, attr)
            if isinstance(val, str) and val:
                return val
    return ""


def compute_compositionality(
    tokens: List,
    shugo_map: Optional[dict] = None,
    lexical_filter: Optional[Callable] = None,
) -> Dict[str, float]:
    """
    語彙組合性（组合性）指標

    指標:
    - 平均形態素長：実義語の表層形（surface）の文字数平均
    - 平均読み長：実義語の読み（仮名）の文字数平均

    ※ lexical_filter を外部から渡せるようにする（密度モジュールの実義語定義と統一するため）
    """
    toks = [t for t in tokens if not _is_punct(t)]

    if lexical_filter is None:
        # デフォルト（近似）
        lexical_filter = lambda x: x.pos1 in {"名詞", "動詞", "形容詞", "副詞", "形状詞"}

    def calc(seq: List) -> Dict[str, float]:
        lex = [t for t in seq if lexical_filter(t)]

        # 平均形態素長（surface）
        char_lens = [len(t.surface) for t in lex if getattr(t, "surface", "")]

        # 平均読み長（reading/pron 等）
        read_lens = [len(_get_reading(t)) for t in lex if _get_reading(t)]

        return {"char": _mean(char_lens), "read": _mean(read_lens)}

    # サブセット
    wago = _filter_by_shugo(toks, shugo_map, "和語")
    kango = _filter_by_shugo(toks, shugo_map, "漢語")
    #gairaigo = _filter_by_shugo(toks, shugo_map, "外来語")
    verbs = _filter_verbs(toks)
    nouns = _filter_nouns(toks)
    adjs = _filter_adjectives(toks)
    advs = _filter_adverbs(toks)
    modifiers = _filter_modifiers(toks, include_keiyodoshi=False)

    a = calc(toks)
    w = calc(wago) if wago else {"char": 0.0, "read": 0.0}
    k = calc(kango) if kango else {"char": 0.0, "read": 0.0}
    #g = calc(gairaigo) if gairaigo else {"char": 0.0, "read": 0.0}
    v = calc(verbs) if verbs else {"char": 0.0, "read": 0.0}
    n = calc(nouns) if nouns else {"char": 0.0, "read": 0.0}
    aj = calc(adjs) if adjs else {"char": 0.0, "read": 0.0}
    av = calc(advs) if advs else {"char": 0.0, "read": 0.0}
    m = calc(modifiers) if modifiers else {"char": 0.0, "read": 0.0}

    return {
        "平均形態素長": a["char"],
        "和語平均形態素長": w["char"],
        "漢語平均形態素長": k["char"],
        #"外来語平均形態素長": g["char"],
        "動詞平均形態素長": v["char"],
        "名詞平均形態素長": n["char"],
        "形容詞平均形態素長": aj["char"],
        "副詞平均形態素長": av["char"],
        "修飾語平均形態素長": m["char"],

        "平均読み長": a["read"],
        "和語平均読み長": w["read"],
        "漢語平均読み長": k["read"],
        #"外来語平均読み長": g["read"],
        "動詞平均読み長": v["read"],
        "名詞平均読み長": n["read"],
        "形容詞平均読み長": aj["read"],
        "副詞平均読み長": av["read"],
        "修飾語平均読み長": m["read"],
    }


# -------------------------
# 簡易テスト（前5ファイル）
# -------------------------
if __name__ == "__main__":
    from pathlib import Path
    import pandas as pd

    from src.lexical_metrics import build_tagger, tokenize
    from src.ref_loader import load_goshu_map  # 你已有的话

    INPUT_DIR = Path("data/input/B-JAS_cleaned")
    MECABRC = Path("resources/mecab/mecabrc")

    # 語種表（存在しない場合は shugo_map=None でも動く）
    GOSHU_TSV = Path("resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv")
    shugo_map = load_goshu_map(GOSHU_TSV)

    tagger = build_tagger(MECABRC)

    files = sorted(INPUT_DIR.glob("*.txt"))[:5]
    rows = []

    for fp in files:
        text = fp.read_text(encoding="utf-8")
        tokens = tokenize(text, tagger)

        res = compute_compositionality(tokens, shugo_map=shugo_map)
        res["file_name"] = fp.name
        rows.append(res)

    df = pd.DataFrame(rows)
    print("✅ 組合性テスト完了（前5ファイル）")
    print(df)