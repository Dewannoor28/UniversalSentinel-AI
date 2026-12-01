import unittest,tempfile,json,csv,zipfile
from pathlib import Path
from unittest.mock import patch
import numpy as np, joblib
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from ai_engine import AI,route,predict_bundle,fusion_prob

class AIAdapterTest(unittest.TestCase):
    def test_formats(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'renamed.bin'; p.write_bytes(b'%PDF-1.7\n'); self.assertEqual(route(p),'PDF')
            p.write_bytes(b'\x7fELF'); self.assertEqual(route(p),'ELF')
            p.write_bytes(b'\xcf\xfa\xed\xfe'); self.assertIsNone(route(p))
            with zipfile.ZipFile(p,'w') as z:z.writestr('AndroidManifest.xml','test')
            self.assertEqual(route(p),'APK')
            q=p.with_name('001_split_config.apk'); p.rename(q); self.assertIsNone(route(q))
    def test_fusions(self):
        P={'a':np.array([.2,.8]),'b':np.array([.6,.4])}
        np.testing.assert_allclose(fusion_prob({'keys':['a','b'],'kind':'RF_XGB_SoftVoting'},P),[.4,.6])
        np.testing.assert_allclose(fusion_prob({'keys':['a','b'],'kind':'LGBM_CAT_WeightedVoting','weights':np.array([.25,.75])},P),[.5,.5])
    def test_stacking_and_adaptive(self):
        P={'a':np.array([.1,.2,.8,.9]),'b':np.array([.2,.3,.7,.8])}; y=[0,0,1,1]
        raw=np.column_stack(list(P.values())); meta=LogisticRegression().fit(raw,y)
        np.testing.assert_allclose(fusion_prob({'keys':['a','b'],'kind':'XGB_ANN_Stacking','meta':meta},P),meta.predict_proba(raw)[:,1])
        cal=[LogisticRegression().fit(np.log(p/(1-p)).reshape(-1,1),y) for p in P.values()]
        q=np.column_stack([m.predict_proba(np.log(p/(1-p)).reshape(-1,1))[:,1] for m,p in zip(cal,P.values())]); w=np.array([1.,2.])*(.25+2*np.abs(q-.5))
        np.testing.assert_allclose(fusion_prob({'keys':['a','b'],'kind':'ACBF_AdaptiveFusion','weights':np.array([1.,2.]),'calibrators':cal,'param':1},P),(q*w).sum(1)/w.sum(1))
    def test_parity_and_fail_closed(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); r=root/'Results_v9/ALL/EMBER_PDF'; m=root/'Trained_Models_v9/ALL/EMBER_PDF'; r.mkdir(parents=True); m.mkdir(parents=True)
            X=np.array([[0.,0.],[0,1],[2,0],[2,1]]); y=[0,0,1,1]
            pipe=Pipeline([('imputer',SimpleImputer()),('model',LogisticRegression())]).fit(X,y)
            schema={'schema':'thrember_v3','file_type':'PDF','feature_count':2,'versions':{}}
            (r/'schema.json').write_text(json.dumps(schema)); b={'schema':schema,'input_features':2,'pipeline':pipe,'threshold':.5}; joblib.dump(b,m/'BEST_validation_F1.joblib')
            (r/'model_comparison.csv').write_text('model\nTest\n'); np.savez(r/'sampled_feature_splits.npz',X_test=X)
            (r/'Test_predictions.csv').write_text('malware_probability\n'+'\n'.join(map(str,predict_bundle(b,X))))
            p=root/'example.pdf'; p.write_bytes(b'%PDF-1.0')
            with patch('ai_engine.extractor',return_value=SimpleNamespace(dim=2)),patch('ai_engine.vector',return_value=X[2:3]):
                self.assertEqual(AI(root,True).assess(p)['status'],'evaluated')
                (r/'Test_predictions.csv').write_text('malware_probability\n0\n0\n0\n0\n')
                self.assertEqual(AI(root,True).assess(p)['status'],'error')
            self.assertEqual(AI(root,False).assess(p)['status'],'off')
if __name__=='__main__': unittest.main()
