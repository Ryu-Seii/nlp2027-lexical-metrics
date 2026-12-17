# src/metrics/density_jp.py
from __future__ import annotations
from typing import Dict, List

from src.lexical_metrics import Token

# 実義語（UniDicの品詞）白名单：
# - 带 “-” 的按前缀匹配（更稳）
# - 不带 “-” 的按品詞大分類 pos1 匹配
JITSUGO_ALLOW = {
    "名詞-普通名詞-副詞可能",
    "名詞-普通名詞-サ変可能",
    "名詞-普通名詞-形状詞可能",
    "名詞-普通名詞-一般",
    "形容詞-一般",
    "形状詞-一般",
    "形状詞-タリ",
    "動詞-一般",
    "副詞",        # 大类允许
    "感動詞-一般",
}

CONTENT_POS1 = {"名詞", "動詞", "形容詞", "副詞", "形状詞"}
INDEPENDENT_POS1 = {"名詞", "動詞", "形容詞", "副詞", "形状詞", "代名詞", "接続詞", "感動詞", "連体詞"}

def _is_punct(tok: Token) -> bool:
    return tok.pos.startswith("補助記号")

def _is_jitsugo(tok: Token) -> bool:
    for rule in JITSUGO_ALLOW:
        if "-" in rule:
            if tok.pos.startswith(rule):
                return True
        else:
            # 大分類（副詞など）
            if tok.pos1 == rule:
                return True
    return False

def _is_content(tok: Token) -> bool:
    return tok.pos1 in CONTENT_POS1

def _is_independent(tok: Token) -> bool:
    return tok.pos1 in INDEPENDENT_POS1

def compute_density(tokens: List[Token]) -> Dict[str, float]:
    """
    語彙密度（密度）
    - 実義語形態素比率 = 実義語形態素数 /（句読点等を除く）総形態素数
    - 内容語形態素比率 = 内容語形態素数 / 総形態素数
    - 独立語形態素比率 = 独立語形態素数 / 総形態素数
    """
    toks = [t for t in tokens if not _is_punct(t)]
    N = len(toks)
    if N == 0:
        return {"実義語形態素比率": 0.0, "内容語形態素比率": 0.0, "独立語形態素比率": 0.0}

    jitsugo = sum(1 for t in toks if _is_jitsugo(t))
    content = sum(1 for t in toks if _is_content(t))
    independent = sum(1 for t in toks if _is_independent(t))

    return {
        "実義語形態素比率": jitsugo / N,
        "内容語形態素比率": content / N,
        "独立語形態素比率": independent / N,
    }




#验证跑代码
if __name__ == "__main__":
    from pathlib import Path
    import pandas as pd

    from src.lexical_metrics import build_tagger, tokenize

    # 路径设置
    INPUT_DIR = Path("data/input/B-JAS_cleaned")
    OUTPUT_DIR = Path("data/output")
    MECABRC = Path("resources/mecab/mecabrc")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 构建 MeCab
    tagger = build_tagger(MECABRC)

    # 只取前 5 个文件（按文件名排序，保证可复现）
    files = sorted(INPUT_DIR.glob("*.txt"))[:5]

    rows = []

    for fp in files:
        text = fp.read_text(encoding="utf-8")
        tokens = tokenize(text, tagger)

        result = compute_density(tokens)
        result["file_name"] = fp.name

        rows.append(result)

    df = pd.DataFrame(rows)

    out_path = OUTPUT_DIR / "density_test_first5.csv"
    df.to_csv(out_path, index=False, encoding="utf-8")

    print("✅ 密度测试完成（前5个文件）")
    print(df)
   