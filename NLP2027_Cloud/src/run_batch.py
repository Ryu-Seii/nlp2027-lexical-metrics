# src/run_batch.py
from __future__ import annotations
from pathlib import Path
import pandas as pd

from src.lexical_metrics import build_tagger, tokenize
from src.ref_loader import load_goshu_map, load_freq_rank_map
from src.io_utils import read_text_auto

from src.metrics.density_jp import compute_density
from src.metrics.diversity_jp import compute_diversity
from src.metrics.difficulty_jp import compute_difficulty
from src.metrics.compositionality_jp import compute_compositionality


# ======================================================
# 主入口（所有路径 & 参数都从外部传入）
# ======================================================
def main(
    INPUT_DIR: Path,
    OUTPUT_CSV: Path,
    MECABRC: Path,
    GOSHU_TSV: Path,
    FREQ_TSV: Path,
    *,
    threshold: int = 5000,
    treat_oov_as_low: bool = True,
    verbose: bool = True,
    research_mode: bool = False,
    cejc_path: Path = None,
    token_output: Path = None,
):
    # ========= 加载资源 =========
    if verbose:
        print("🔹 Loading resources...")

    tagger = build_tagger(MECABRC)
    shugo_map = load_goshu_map(GOSHU_TSV)
    freq_rank_map = load_freq_rank_map(FREQ_TSV)

    if research_mode:
        from src.metrics.research_jp import load_reference, compute_research
        bccwj = load_reference(FREQ_TSV)
        cejc_path = Path(cejc_path) if cejc_path else Path(__file__).resolve().parents[1] / "resources/lexicon/2_cejc_frequencylist_token.tsv"
        cejc = load_reference(cejc_path)
    token_rows = []
    # ========= 批量处理 =========
    files = sorted(INPUT_DIR.glob("*.txt"))
    rows = []

    if verbose:
        print(f"🔹 Processing {len(files)} files...")

    for i, fp in enumerate(files, start=1):
        # ---- 自动解码读取文本 ----
        text = read_text_auto(fp)
        tokens = tokenize(text, tagger)


        # ---- 四大指标 ----
        row = {"file_name": fp.name}

        if not research_mode:
            row.update(compute_density(tokens))
            row.update(compute_diversity(tokens, shugo_map=shugo_map))
            row.update(
                compute_difficulty(
                    tokens,
                    freq_rank_map=freq_rank_map,
                    shugo_map=shugo_map,
                    threshold=threshold,
                    treat_oov_as_low=treat_oov_as_low,
                )
            )
            row.update(
                compute_compositionality(
                    tokens,
                    shugo_map=shugo_map,
                )
            )

        if research_mode:
            row = {"file_name": fp.name, **compute_research(tokens, bccwj, cejc, threshold)}
            if token_output is not None:
                from dataclasses import asdict
                from src.metrics.research_jp import key, valid, CONTENT
                for j,t in enumerate(tokens,1):
                    hit = bccwj.get(key(t), (None,None,None))
                    token_rows.append({"file_name": fp.name, "token_id": j, **asdict(t), "included": valid(t), "function": ("CW" if t.pos1 in CONTENT else "FW") if valid(t) else "", "origin": hit[2], "BCCWJ_pmw": hit[0], "BCCWJ_rank": hit[1], "CEJC_pmw": cejc.get(key(t),(None,))[0] if cejc is not None else None})
        rows.append(row)

        # ---- 进度提示 ----
        if verbose and (i % 10 == 0 or i == len(files)):
            print(f"  processed {i}/{len(files)}")

    # ========= 输出 =========
    df = pd.DataFrame(rows)

    if not df.empty:
        cols = ["file_name"] + [c for c in df.columns if c != "file_name"]
        df = df[cols]

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    if research_mode and token_output is not None:
        token_output.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(token_rows).to_csv(token_output,index=False,encoding="utf-8-sig")
    if verbose:
        print("✅ Done!")
        print(f"📄 Output saved to: {OUTPUT_CSV}")
        print(f"📊 Shape: {df.shape}")

    return df


# ======================================================
# 命令行直接运行用（Streamlit 不会走这里）
# ======================================================
if __name__ == "__main__":
    main(
        INPUT_DIR=Path("data/input/B-JAS_cleaned"),
        OUTPUT_CSV=Path("data/output/B_JAS_lexical_metrics.csv"),
        MECABRC=Path("resources/mecab/mecabrc"),
        GOSHU_TSV=Path("resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv"),
        FREQ_TSV=Path("resources/lexicon/BCCWJ_frequencylist_suw_ver1_0.tsv"),
        threshold=5000,
        treat_oov_as_low=True,
        verbose=True,
    )


#跑代码要执行以下步骤：
# source venv/bin/activate
# python -m src.run_batch