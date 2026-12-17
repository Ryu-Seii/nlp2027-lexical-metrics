import streamlit as st
from pathlib import Path
import shutil
from src.cloud_resources import MANIFEST, download, validate
import tempfile
from src.run_batch import main   # ✅ 调你已经写好的 main
BASE_DIR = Path(__file__).resolve().parent #设置绝对路径
# ===============================
# 基本设置
# ===============================
st.set_page_config(
    page_title="Japanese Lexical Metrics Analyzer",
    layout="wide",
)

st.title("📊 日本語語彙指標 自動分析ツール")
st.caption("（研究・授業用 / MeCab + UniDic + BCCWJ + CEJC）")

# ===============================
# 文件上传
# ===============================
research_mode = st.radio("分析モード", ["NLP2027 研究モード", "従来モード"]) == "NLP2027 研究モード"
if research_mode:
    st.caption("参照コーパス：BCCWJ・CEJC（公式配布元から取得、SHA-256検証）")
st.warning("Cloud Edition：UniDic-lite 2.1.2 を使用。本地版との一致を確認するまでは研究本分析に使用しないでください。")
@st.cache_data(show_spinner=False)
def official_reference(name):
    return download(name)

with st.sidebar:
    st.header("参照資源の設定")
    st.caption("通常は公式配布元から自動取得します。取得失敗時のみ、同じ研究版のTSVを指定してください。")
    consent = st.checkbox("参照資源の利用条件を確認し、研究・教育目的で使用します")
    if not consent:
        st.info("利用条件を確認してください。")
        st.stop()
    ref_bytes = {}
    for name in ("BCCWJ", "CEJC") if research_mode else ("BCCWJ",):
        manual = st.file_uploader(f"{name}（自動取得失敗時のみ）", type=["tsv"], key=f"ref_{name}")
        try:
            with st.spinner(f"{name} 確認中"):
                ref_bytes[name] = validate(name, manual.getvalue()) if manual else official_reference(name)
            st.success(f"{name}: SHA-256 OK")
        except Exception as exc:
            st.error(f"{name}: {exc}")
    if len(ref_bytes) != (2 if research_mode else 1):
        st.stop()

st.subheader("分析対象テキスト")
uploaded_files = st.file_uploader(
    "日本語テキスト（.txt）をアップロードしてください",
    type=["txt"],
    accept_multiple_files=True,
)
if not uploaded_files:
    st.info("⬆️ 分析したいテキストファイルをアップロードしてください")
    st.stop()

# ===============================
# 参数设置（可选）
# ===============================
threshold = st.number_input(
    "低頻語の閾値（頻度順位）",
    min_value=1000,
    max_value=50000,
    value=5000,
    step=500,
)
# ===============================
# 指标选择（方法A：只控制显示，不影响计算）
# ===============================
st.subheader("✅ 分析する指標を選択")

selected_groups = st.multiselect(
    "指標カテゴリ（複数選択可）",
    [
        "密度（Density）",
        "多様性（Diversity）",
        "難度（Difficulty）",
        "形態・音韻複雑性（M-P Complexity）",
    ],
    default=[
        "密度（Density）",
        "多様性（Diversity）",
        "難度（Difficulty）",
        "形態・音韻複雑性（M-P Complexity）",
    ],
)

# 各カテゴリ对应的列名（和 run_batch 输出保持一致）
GROUP_COLUMNS = {
    "密度（Density）": [
        "実義語形態素比率",
        "内容語形態素比率",
        "独立語形態素比率",
    ],
    "多様性（Diversity）": [
        "Uber", "和語Uber", "漢語Uber", "外来語Uber", "動詞Uber","名詞Uber", "形容詞Uber", "副詞Uber", "修飾語Uber",
        "STTR", "和語STTR", "漢語STTR", "外来語STTR", "動詞STTR","名詞STTR", "形容詞STTR", "副詞STTR", "修飾語STTR",
        "STTR_ST", "和語STTR_ST", "漢語STTR_ST", "外来語STTR_ST", "動詞STTR_ST","名詞STTR_ST", "形容詞STTR_ST", "副詞STTR_ST", "修飾語STTR_ST",
        "Guiraud", "和語Guiraud", "漢語Guiraud", "外来語Guiraud","動詞Guiraud","名詞Guiraud", "形容詞Guiraud", "副詞Guiraud", "修飾語Guiraud",
        # 如果你后面加 Guiraud，就在这里继续补
    ],
    "難度（Difficulty）": [
        "低頻実義語タイプ比率",
        "和語低頻実義語タイプ比率",
        "漢語低頻実義語タイプ比率",
        "外来語低頻実義語タイプ比率",
        "動詞低頻実義語タイプ比率",
        "名詞低頻実義語タイプ比率",
        "形容詞低頻実義語タイプ比率",
        "副詞低頻実義語タイプ比率",
        "修飾語低頻実義語タイプ比率",

        "低頻実義語トークン比率",
        "和語低頻実義語トークン比率",
        "漢語低頻実義語トークン比率",
        "外来語低頻実義語トークン比率",
        "動詞低頻実義語トークン比率",
        "名詞低頻実義語トークン比率",
        "形容詞低頻実義語トークン比率",
        "副詞低頻実義語トークン比率",
        "修飾語低頻実義語トークン比率",
    ],
    "形態・音韻複雑性（M-P Complexity）": [
        "平均形態素長",
        "和語平均形態素長",
        "漢語平均形態素長",
        "外来語平均形態素長",
        "動詞平均形態素長",
        "名詞平均形態素長",
        "形容詞平均形態素長",
        "副詞平均形態素長",
        "修飾語平均形態素長",

        "平均読み長",
        "和語平均読み長",
        "漢語平均読み長",
        "外来語平均読み長",
        "動詞平均読み長",
        "名詞平均読み長",
        "形容詞平均読み長",
        "副詞平均読み長",
        "修飾語平均読み長",
    ],
}

# ===============================
# 执行分析
# ===============================
if st.button("▶ 分析を開始する"):
    with st.spinner("分析中です。しばらくお待ちください..."):
        # ---- 创建临时目录 ----
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir) / "input"
            output_dir = Path(tmpdir) / "output"

            input_dir.mkdir()
            output_dir.mkdir()

            # ---- 保存上传文件 ----
            for f in uploaded_files:
                fp = input_dir / Path(f.name).name
                fp.write_bytes(f.getvalue())  # 👈 原始字节写入，编码交给 read_text_auto

            output_csv = output_dir / "lexical_metrics.csv"


            # ---- 调用你的主函数 ----
            ref_dir = Path(tmpdir) / "refs"
            ref_dir.mkdir()
            for name, data in ref_bytes.items():
                (ref_dir / MANIFEST[name]["filename"]).write_bytes(data)
            bccwj_path = ref_dir / MANIFEST["BCCWJ"]["filename"]
            cejc_path = ref_dir / MANIFEST["CEJC"]["filename"] if research_mode else None
            df = main(INPUT_DIR=input_dir,
                      OUTPUT_CSV=output_csv,
                      MECABRC=BASE_DIR / "resources/mecab/mecabrc",
                      GOSHU_TSV=bccwj_path,
                      FREQ_TSV=bccwj_path,
                      threshold=threshold,
                      treat_oov_as_low=True,
                      verbose=False,
                      research_mode=research_mode,
                      cejc_path=cejc_path,
                      token_output=output_dir / "tokens.csv" if research_mode else None,
            )
            # ===============================
            # 根据勾选的指标筛选列（方法A核心）
            # ===============================
            cols = ["file_name"]
            for g in selected_groups:
                cols.extend(GROUP_COLUMNS.get(g, []))

            # 只保留 df 中实际存在的列（防止 KeyError）
            cols = [c for c in cols if c in df.columns]

            df_view = df.copy() if research_mode else df[cols].copy()
            if research_mode:
                st.session_state["research_tokens"] = (output_dir / "tokens.csv").read_bytes()


    st.session_state["cloud_result"] = (research_mode, df_view)

if "cloud_result" in st.session_state and st.session_state["cloud_result"][0] == research_mode:
    df_view = st.session_state["cloud_result"][1]
    st.success("✅ 分析が完了しました！")

    # ===============================
    # 显示 & 下载
    # ===============================
    st.subheader("📄 分析結果（プレビュー）")
    # st.dataframe(df, use_container_width=True) #显示无需勾选的所有结果
    st.dataframe(df_view, use_container_width=True)

    # ===============================
    # CSV 下载（UTF-8 BOM，Excel 不乱码）
    # ===============================
    csv_bytes = df_view.to_csv(
        index=False,
        encoding="utf-8-sig"
    ).encode("utf-8-sig")

    st.download_button(
    label="⬇ CSV をダウンロード",
    data=csv_bytes,
    file_name="lexical_metrics.csv",
    mime="text/csv",
)


    # 启动方法：source venv/bin/activate
    # python -m streamlit run streamlit_app.py
if research_mode and "research_tokens" in st.session_state:
    st.download_button("形態素解析結果 CSV", st.session_state["research_tokens"], "tokens.csv", "text/csv")
