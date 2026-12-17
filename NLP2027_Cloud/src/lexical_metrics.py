from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import MeCab

@dataclass
class Token:
    surface: str
    lemma: str
    pos: str          # e.g., 名詞-普通名詞-一般
    pos1: str         # e.g., 名詞
    pos_detail: str   # e.g., 普通名詞-一般 (without pos1)
    reading: str = ""


def _parse_unidic_line(line: str) -> Optional[Token]:
    """
    UniDic (mecab-unidic) default output format (tab-separated):
    surface \t reading? \t pron? \t lemma \t POS \t ...
    Example:
    発達 ハッタツ ハッタツ 発達 名詞-普通名詞-サ変可能 ...
    """
    line = line.strip()
    if not line or line == "EOS":
        return None
    parts = line.split("\t")
    if len(parts) < 5:
        return None

    surface = parts[0]
    reading = parts[1] if len(parts) >= 2 else ""
    lemma = parts[3] if len(parts) >= 4 else surface
    pos = parts[4] if len(parts) >= 5 else ""

    pos1 = pos.split("-")[0] if pos else ""
    pos_detail = pos[len(pos1) + 1 :] if (pos and "-" in pos) else ""

    return Token(surface=surface, lemma=lemma, pos=pos, pos1=pos1, pos_detail=pos_detail, reading=reading)


def build_tagger(mecabrc_path: Path) -> MeCab.Tagger:
    # Cloud edition: mecabrc_path retained for API compatibility; not used.
    import unidic_lite
    # Cloud dictionary; explicit output matches the local UniDic field layout.
    dicdir = Path(unidic_lite.DICDIR)
    fmt = r"%m\t%f[9]\t%f[6]\t%f[7]\t%F-[0,1,2,3]\n"
    unk = r"%m\t*\t*\t%m\t%F-[0,1,2,3]\n"
    t = MeCab.Tagger(f'-r /dev/null -d "{dicdir}" -F "{fmt}" -U "{unk}" -E "EOS\\n"')
    # 防止 MeCab 内部 GC 引用问题（偶发）
    t.parse("")
    return t


def tokenize(text: str, tagger: MeCab.Tagger) -> List[Token]:
    parsed = tagger.parse(text)
    tokens: List[Token] = []
    for line in parsed.splitlines():
        tok = _parse_unidic_line(line)
        if tok:
            tokens.append(tok)
    return tokens

# -----------------------------
# 你可以按论文定义在这里维护“词类集合”
# -----------------------------
# UniDic 的 pos 是类似：
# 名詞-普通名詞-一般 / 動詞-非自立可能 / 形容詞-一般 / 副詞 / 形状詞-一般 / 感動詞-一般 ...
CONTENT_POS1 = {"名詞", "動詞", "形容詞", "副詞", "形状詞"}  # 内容词（可按你定义微调）
INDEPENDENT_POS1 = {"名詞", "動詞", "形容詞", "副詞", "形状詞", "代名詞", "接続詞", "感動詞", "連体詞"}

# 如果你要“实义词”按更细 UniDic pos_detail 控制，可以在这里写白名单：
# 例：名詞-普通名詞-副詞可能 / 名詞-普通名詞-サ変可能 / 形状詞-一般 ...（按你之前那套定义）
# 这里先给一个可用骨架：pos 前缀匹配
LEXICAL_POS_PREFIX = {
    "名詞-普通名詞",
    "動詞",
    "形容詞",
    "副詞",
    "形状詞",
    "感動詞",
}

def is_lexical(tok: Token) -> bool:
    return any(tok.pos.startswith(pfx) for pfx in LEXICAL_POS_PREFIX)


def is_content(tok: Token) -> bool:
    return tok.pos1 in CONTENT_POS1


def is_independent(tok: Token) -> bool:
    return tok.pos1 in INDEPENDENT_POS1


def load_reference_table(path: Path) -> pd.DataFrame:
    """
    读取你的参考表（例如：词频、熟悉度、抽象度等）
    约定：至少包含一列 lemma（或你指定的键），用于 join
    """
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    return pd.read_csv(path)


def compute_metrics(tokens: List[Token], ref: Optional[pd.DataFrame] = None,
                    ref_key: str = "lemma") -> Dict[str, float]:
    """
    先给你一组常用“词汇复杂度/密度”骨架指标：
    - token_count
    - type_count (lemma)
    - ttr
    - guiraud
    - lexical_density (lexical tokens / all tokens excluding punctuation)
    - content_token_ratio
    - independent_token_ratio

    你后续的“深度/访问性/抽象度/熟悉度”等可以在这里继续加（通过 ref join）。
    """
    # 去掉标点符号（UniDic 常见：補助記号-句点 等）
    non_punct = [t for t in tokens if not t.pos.startswith("補助記号")]

    N = len(non_punct)
    if N == 0:
        return {
            "token_count": 0,
            "type_count": 0,
            "ttr": 0.0,
            "guiraud": 0.0,
            "lexical_density": 0.0,
            "content_token_ratio": 0.0,
            "independent_token_ratio": 0.0,
        }

    lemmas = [t.lemma for t in non_punct]
    V = len(set(lemmas))

    lexical_tokens = sum(1 for t in non_punct if is_lexical(t))
    content_tokens = sum(1 for t in non_punct if is_content(t))
    independent_tokens = sum(1 for t in non_punct if is_independent(t))

    ttr = V / N
    guiraud = V / (N ** 0.5)

    out = {
        "token_count": float(N),
        "type_count": float(V),
        "ttr": float(ttr),
        "guiraud": float(guiraud),
        "lexical_density": float(lexical_tokens / N),
        "content_token_ratio": float(content_tokens / N),
        "independent_token_ratio": float(independent_tokens / N),
    }

    # ---- 示例：如果参考表有 “abstractness / familiarity”等列，可在这里加均值 ----
    if ref is not None and ref_key in ref.columns:
        df_tok = pd.DataFrame({"lemma": lemmas})
        df_join = df_tok.merge(ref, left_on="lemma", right_on=ref_key, how="left")

        # 如果你的表里有这些列，就自动算均值（没有就跳过）
        for col in ["abstractness", "familiarity", "frequency"]:
            if col in df_join.columns:
                out[f"mean_{col}"] = float(df_join[col].dropna().mean()) if df_join[col].notna().any() else 0.0

    return out