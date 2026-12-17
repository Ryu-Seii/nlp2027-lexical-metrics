# src/metrics/difficulty_jp.py
from __future__ import annotations
from typing import Dict, List, Optional, Set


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

def _low_freq_lemmas(
    lemmas: Set[str],
    freq_rank_map: dict,
    threshold: int,
    treat_oov_as_low: bool = True,
) -> Set[str]:
    """
    freq_rank_map: lemma -> 頻度順位（小さいほど高頻度）
    threshold: 例）5000（rank > 5000 を低頻とみなす）
    treat_oov_as_low: 頻度表に存在しない語彙（OOV）も低頻度語とみなす
    """
    low: Set[str] = set()

    for lm in lemmas:
        r = freq_rank_map.get(lm)

        # OOV（表にない語）を低頻扱いにする
        if r is None:
            if treat_oov_as_low:
                low.add(lm)
            continue

        # rank が文字列/float/NaN でも安全に扱う
        try:
            rr = int(str(r).strip())
        except ValueError:
            if treat_oov_as_low:
                low.add(lm)
            continue

        if rr > threshold:
            low.add(lm)

    return low


def compute_difficulty(
    tokens: List,
    freq_rank_map: dict,
    threshold: int = 5000,
    shugo_map: Optional[dict] = None,
    lexical_filter=None,
    treat_oov_as_low: bool = True,
) -> Dict[str, float]:
    """
    語彙難度 指標
    - 低頻実義語タイプ比率 = 低頻実義語タイプ数 / 実義語タイプ総数
    - 低頻実義語トークン比率 = 低頻実義語トークン数 / 実義語トークン総数

    低頻の定義：
      rank が 1～threshold（例:5000）に含まれない語（rank > threshold）を低頻とする。
      さらに，頻度表に存在しない語彙（OOV）も低頻度語として扱う（treat_oov_as_low=True）。

    ※ 実義語判定 lexical_filter は外部から渡せる（密度モジュールと同一定義にするため）
    """
    toks = [t for t in tokens if not _is_punct(t)]

    if lexical_filter is None:
        # デフォルト（近似）：名詞/動詞/形容詞/副詞/形状詞を実義語扱い
        # 密度モジュールの「実義語」定義に合わせたい場合は lexical_filter を渡して置き換える
        lexical_filter = lambda x: x.pos1 in {"名詞", "動詞", "形容詞", "副詞", "形状詞"}

    def calc(seq: List) -> Dict[str, float]:
        lex_toks = [t for t in seq if lexical_filter(t)]
        if not lex_toks:
            return {"type": 0.0, "token": 0.0, "oov_rate": 0.0}

        types = set(t.lemma for t in lex_toks)

        # 低頻タイプ集合（OOVも低頻とみなす）
        low_types = _low_freq_lemmas(
            types, freq_rank_map, threshold, treat_oov_as_low=treat_oov_as_low
        )

        low_token = sum(1 for t in lex_toks if t.lemma in low_types)

        # （任意）OOV率：頻度表に存在しないタイプの比率（診断用。不要なら出力から外してOK）
        oov_types = sum(1 for lm in types if freq_rank_map.get(lm) is None)
        oov_rate = oov_types / len(types) if types else 0.0

        return {
            "type": len(low_types) / len(types) if types else 0.0,
            "token": low_token / len(lex_toks),
            "oov_rate": oov_rate,
        }

    # サブセット（語種・動詞）
    wago = _filter_by_shugo(toks, shugo_map, "和語")
    kango = _filter_by_shugo(toks, shugo_map, "漢語")
    gairaigo = _filter_by_shugo(toks, shugo_map, "外来語")
    verbs = _filter_verbs(toks)
    nouns = _filter_nouns(toks)
    adjs = _filter_adjectives(toks)
    advs = _filter_adverbs(toks)
    modifiers = _filter_modifiers(toks, include_keiyodoshi=False)

    all_res = calc(toks)
    wago_res = calc(wago) if wago else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    kango_res = calc(kango) if kango else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    gairaigo_res = calc(gairaigo) if gairaigo else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    verb_res = calc(verbs) if verbs else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    noun_res = calc(nouns) if nouns else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    adj_res = calc(adjs) if adjs else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    adv_res = calc(advs) if advs else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}
    mod_res = calc(modifiers) if modifiers else {"type": 0.0, "token": 0.0, "oov_rate": 0.0}

    return {
        # type
        "低頻実義語タイプ比率": all_res["type"],
        "和語低頻実義語タイプ比率": wago_res["type"],
        "漢語低頻実義語タイプ比率": kango_res["type"],
        #"外来語低頻実義語タイプ比率": gairaigo_res["type"],
        "動詞低頻実義語タイプ比率": verb_res["type"],
        "名詞低頻実義語タイプ比率": noun_res["type"],
        "形容詞低頻実義語タイプ比率": adj_res["type"],
        "副詞低頻実義語タイプ比率": adv_res["type"],
        "修飾語低頻実義語タイプ比率": mod_res["type"],
        # token
        "低頻実義語トークン比率": all_res["token"],
        "和語低頻実義語トークン比率": wago_res["token"],
        "漢語低頻実義語トークン比率": kango_res["token"],
        #"外来語低頻実義語トークン比率": gairaigo_res["token"],
        "動詞低頻実義語トークン比率": verb_res["token"],
        "名詞低頻実義語トークン比率": noun_res["token"],
        "形容詞低頻実義語トークン比率": adj_res["token"],
        "副詞低頻実義語トークン比率": adv_res["token"],
        "修飾語低頻実義語トークン比率": mod_res["token"],
        # diagnostics（可删）
        # "OOVタイプ比率": all_res["oov_rate"],
    }


# -------------------------
# 簡易テスト（前5ファイル）
# -------------------------
if __name__ == "__main__":
    from pathlib import Path
    import pandas as pd

    from src.lexical_metrics import build_tagger, tokenize
    from src.ref_loader import load_freq_rank_map, load_goshu_map

    INPUT_DIR = Path("data/input/B-JAS_cleaned")
    MECABRC = Path("resources/mecab/mecabrc")

    # 频度表（lemma -> rank）
    FREQ_TSV = Path("resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv")
    freq_rank_map = load_freq_rank_map(FREQ_TSV)

    # 語種表（lemma -> 和語/漢語/外来語）
    # 你如果还没准备 goshu_map 表，可以先注释掉这两行，并把 shugo_map=None 传入
    GOSHU_TSV = Path("resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv")
    shugo_map = load_goshu_map(GOSHU_TSV)

    tagger = build_tagger(MECABRC)

    files = sorted(INPUT_DIR.glob("*.txt"))[:5]
    rows = []

    for fp in files:
        text = fp.read_text(encoding="utf-8")
        tokens = tokenize(text, tagger)

        res = compute_difficulty(
            tokens,
            freq_rank_map=freq_rank_map,
            threshold=5000,
            shugo_map=shugo_map,
            treat_oov_as_low=True,
        )
        res["file_name"] = fp.name
        rows.append(res)

    df = pd.DataFrame(rows)
    print("✅ 難度テスト完了（前5ファイル）")
    print(df)