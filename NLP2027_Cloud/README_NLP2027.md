> Historical local-edition documentation. For Cloud Edition use README.md instead.

# NLP2027 research mode (local experimental version)

Copy this project to a separate directory; keep your existing project unchanged. The original legacy mode and metrics remain available. The archive includes the original BCCWJ TSV but not the old B-JAS data or software registration documents.

## Run on your Mac

Use the Python environment in which your original app works (MeCab + UniDic + pandas + Streamlit). Verify `resources/mecab/mecabrc` points to your installed dictionary. Run `python -m streamlit run streamlit_app.py` from this project directory. Select NLP2027 研究モード and upload S1/S2/W1/W2 TXT files. Download the metrics CSV and token CSV; use a unique filename for each text. The old group selector is only applied to legacy mode.

## CEJC integration (v2)

The original supplied CEJC TSV is bundled at `resources/lexicon/2_cejc_frequencylist_token.tsv`. Research mode loads it automatically, including when called from Python without an explicit CEJC path. The optional UI upload overrides this file. Native columns `語彙素`, `品詞`, `pmw`, `rank`, `語種` are recognized directly; normalized English headers remain supported. Only overall corpus PMW is used (not subgroup PMW or raw frequency). The supplied table has 21,020 rows; five rows without lemma are excluded. Duplicate lemma/full-POS keys are aggregated by summing PMW, consistent with the BCCWJ lookup granularity. No reading-level disambiguation is performed. Unmatched tokens are excluded from the mean and reported through coverage fields. Word origin classification remains based on BCCWJ, unchanged from v1. No range or psycholinguistic metrics are added in this release.

## Definitions

Six groups: AW (exclude punctuation/symbol/space), CW (original POS1 definition: 名詞・動詞・形容詞・副詞・形状詞), FW (remaining included tokens, operational definition; includes interjections etc.), WAGO/KANGO/GAIRAIGO (BCCWJ wType 和/漢/外). Origin is assigned by exact lemma + full POS match; ambiguous or unmatched origins are counted as OTHER, not forced into a category. Review coverage before modeling. This operational definition of FW is not a universal linguistic definition.

Six metric families per group (36 candidate columns): Guiraud = V/sqrt(N), V uses lemma+POS; Mean_Surface_Length = mean surface character count; Mean_Reading_Length = mean reading character count, not mora count; Mean_Log_FPM_BCCWJ and CEJC = mean log10(1+pmw) of matched tokens; Low_Rank_Token_Ratio_BCCWJ = fraction of rank-matched tokens with rank > threshold (default 5000). Reference rows sharing lemma/POS are summed for PMW and assigned minimum source rank; this is a rank proxy, not a re-ranked aggregate. Missing reference matches are excluded, not treated as low-frequency words. Empty groups and undefined metrics are blank, not zero. A single token has Guiraud=1. QC includes token/type counts, reference matches and coverage, reading counts and rank counts. The new definitions intentionally differ from some legacy measures (which use lemma only, content-only lengths, and zero for missing); do not combine old and new values in one model.

For RQ1, initially compare AW vs AW+CW/FW vs AW+WAGO/KANGO; keep GAIRAIGO as a candidate pending coverage. For RQ2 use the same features across modalities and learner-grouped splits. No statistical models are run here.

## Validation status

Python syntax checks and synthetic-token tests against the bundled real BCCWJ table passed. MeCab and its UniDic dictionary are unavailable in the build environment, so live tokenization, the Streamlit UI have not been end-to-end tested. Verify a few real texts locally, especially exact POS/lemma matching and reading fields, before running all data.

CEJC v2: actual TSV loading and synthetic-token metric tests are documented in `tests/test_cejc.py`.
