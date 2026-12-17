import unittest
from pathlib import Path
from types import SimpleNamespace
import math
from src.metrics.research_jp import load_reference, compute_research

class TestCEJC(unittest.TestCase):
    def test_actual_tables(self):
        base=Path(__file__).resolve().parents[1]/'resources/lexicon'
        cejc=load_reference(base/'2_cejc_frequencylist_token.tsv')
        bccwj=load_reference(base/'BCCWJ_frequencylist_suw_ver1_0.tsv')
        self.assertEqual(len(cejc),20755)
        self.assertAlmostEqual(cejc[('だ','助動詞')][0],49228.598005,places=5)
        keys=[('だ','助動詞'),('そう','副詞'),('存在しないテスト語','名詞-普通名詞-一般')]
        tokens=[SimpleNamespace(surface=l,lemma=l,pos=p,pos1=p.split('-')[0],reading='テスト') for l,p in keys]
        result=compute_research(tokens,bccwj,cejc)
        self.assertEqual(result['QC_Matched_N_CEJC_AW'],2)
        self.assertAlmostEqual(result['QC_Coverage_CEJC_AW'],2/3)
        self.assertAlmostEqual(result['Mean_Log_FPM_CEJC_AW'],sum(math.log10(1+cejc[k][0]) for k in keys[:2])/2)
        self.assertAlmostEqual(result['Mean_Log_FPM_CEJC_FW'],math.log10(1+cejc[keys[0]][0]))
        self.assertAlmostEqual(result['Mean_Log_FPM_CEJC_CW'],math.log10(1+cejc[keys[1]][0]))

if __name__=='__main__': unittest.main()
