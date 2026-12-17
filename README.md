# NLP2027 Research Cloud Edition (deployment candidate)

Separate from the working Mac local edition. Never overwrite the local project.

## Deploy
1. Create a new **private** GitHub repository `nlp2027-lexical-metrics` (no initial README).
2. Upload the contents of this folder, not the parent folder or zip. Do not upload learner data, local virtual environments, or frequency tables.
3. At https://share.streamlit.io/ create an app from the new repo, branch `main`, entrypoint `streamlit_app.py`, Python **3.11**, private access. Suggested subdomain `nlp2027-lexical-metrics` (subject to availability).
4. Confirm the corpus terms in the sidebar. The app attempts official downloads and compares SHA-256 with the two exact TSVs used by the local V2 project. If it cannot retrieve matching bytes, supply the corresponding original TSV in the sidebar only if your permission permits cloud processing; otherwise stop. No frequency lists are distributed with this repository. The CEJC download candidate is the monitor 2022.01 archive; exact identity has not been verified online, and the hash check prevents substitution.
5. Upload non-personal synthetic Japanese TXT, run NLP2027 research mode and download both CSV files. Verify values against the local edition before any research use.

## Dependencies and parity
The cloud tagger uses `mecab-python3` and `unidic-lite` (based on UniDic 2.1.2), not the Mac `/opt/homebrew` dictionary. It explicitly requests the five fields expected by the original parser. Unknown word formatting may differ. Package versions are deployment choices, not an export of the user's Mac environment. Do not combine cloud and local results until tokenization, matching, missing values and numerical outputs have been compared. The legacy and research metric modules have not been changed. The reference loader now reads only required columns for memory efficiency. Both download buttons persist results in the browser session. Automatic reference downloads are cached by Streamlit, not permanently stored; if unavailable, manual uploads may be needed again after a new session.

## Reference terms
- BCCWJ v1.0: https://clrd.ninjal.ac.jp/bccwj/freq-list.html ; DOI https://doi.org/10.15084/00003218. Consult the manual for redistribution restrictions.
- CEJC: https://www2.ninjal.ac.jp/conversation/cejc-monitor/cejc-wc.html ; full release https://www2.ninjal.ac.jp/conversation/cejc/cejc-wc.html . Consult the applicable version's terms.

## Validation
Python compilation, reference SHA-256 validation/rejection, and the original CEJC calculation unit test with the actual local reference tables passed in the build environment. Live HTTP retrieval, MeCab/UniDic runtime, Streamlit interface, cloud memory consumption and local-cloud parity have not been validated. The reference-dependent test requires the original tables in `resources/lexicon/` (ignored by Git). No cloud account/repository/app has been created by this package.

Learner files must not be committed. Use synthetic test data in the cloud until applicable research consent and data protection requirements have been confirmed.
