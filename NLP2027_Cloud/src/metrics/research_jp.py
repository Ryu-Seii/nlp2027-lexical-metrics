"""NLP2027 parallel metrics; separate from legacy definitions."""
import math
from collections import defaultdict
from statistics import mean
import pandas as pd

CONTENT = {'名詞','動詞','形容詞','副詞','形状詞'}
ORIGINS = {'和':'WAGO','漢':'KANGO','外':'GAIRAIGO'}

def load_reference(path, lemma_col='lemma', pos_col='pos', pmw_col='pmw', rank_col='rank', origin_col='wType'):
    """Explicit column mapping; PMW must already be per million. Aggregate sublemma rows by lemma/POS."""
    header = pd.read_csv(path, sep='\t', encoding='utf-8-sig', nrows=0).columns
    if {'語彙素', '品詞', 'pmw'}.issubset(header):
        lemma_col, pos_col, origin_col = '語彙素', '品詞', '語種'
    wanted = {lemma_col, pos_col, pmw_col, rank_col, origin_col}
    df = pd.read_csv(path, sep='\t', encoding='utf-8-sig', dtype=str,
                     usecols=lambda c: c in wanted)
    required = [lemma_col,pos_col,pmw_col]
    if not set(required).issubset(df):
        raise ValueError(f'{path}: required {required}; actual {list(df.columns)}')
    out = {}
    cols = [lemma_col,pos_col,pmw_col]
    for c in (rank_col,origin_col):
        if c not in df: df[c] = None
        cols.append(c)
    for lemma,pos,f,r,o in df[cols].itertuples(index=False,name=None):
        if pd.isna(lemma) or pd.isna(pos): continue
        f = float(f)
        if not math.isfinite(f) or f < 0: raise ValueError(f'Invalid PMW: {lemma}/{pos}')
        r = float(r) if pd.notna(r) else None
        o = str(o) if pd.notna(o) else None
        k = (lemma,pos)
        if k not in out: out[k] = (f,r,o)
        else:
            old,rank,origin = out[k]
            out[k] = (old+f,min(x for x in (rank,r) if x is not None) if rank is not None or r is not None else None,origin if origin==o else None)
    return out

def valid(t):
    return bool(t.surface.strip()) and t.pos1 not in {'補助記号','記号','空白'}

def key(t):
    return (t.lemma if t.lemma not in ('','*') else t.surface,t.pos)

def avg(seq):
    return mean(seq) if seq else None

def compute_research(tokens, bccwj, cejc=None, threshold=5000):
    aw = [t for t in tokens if valid(t)]
    groups = {'AW':aw,'CW':[t for t in aw if t.pos1 in CONTENT], 'FW':[t for t in aw if t.pos1 not in CONTENT]}
    for label in ORIGINS.values():
        groups[label] = [t for t in aw if ORIGINS.get(bccwj.get(key(t),(None,None,None))[2]) == label]
    out = {'QC_ORIGIN_OTHER_N':len(aw)-sum(len(groups[x]) for x in ORIGINS.values())}
    for g,seq in groups.items():
        n=len(seq); v=len(set(key(t) for t in seq))
        out[f'QC_N_{g}']=n; out[f'QC_V_{g}']=v
        out[f'Guiraud_{g}']=v/math.sqrt(n) if n else None
        out[f'Mean_Surface_Length_{g}']=avg([len(t.surface) for t in seq])
        readings=[len(t.reading) for t in seq if t.reading not in ('','*')]
        out[f'Mean_Reading_Length_{g}']=avg(readings)
        out[f'QC_Reading_N_{g}']=len(readings)
        for name,ref in [('BCCWJ',bccwj),('CEJC',cejc)]:
            hits=[ref[key(t)] for t in seq if ref is not None and key(t) in ref]
            out[f'Mean_Log_FPM_{name}_{g}']=avg([math.log10(1+h[0]) for h in hits])
            out[f'QC_Matched_N_{name}_{g}']=len(hits) if ref is not None else None
            out[f'QC_Coverage_{name}_{g}']=len(hits)/n if n and ref is not None else None
        ranks=[bccwj[key(t)][1] for t in seq if key(t) in bccwj and bccwj[key(t)][1] is not None]
        out[f'Low_Rank_Token_Ratio_BCCWJ_{g}']=avg([int(r>threshold) for r in ranks])
        out[f'QC_Ranked_N_{g}']=len(ranks)
    return out
