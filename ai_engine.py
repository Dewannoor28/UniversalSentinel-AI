"""Read-only inference for locally trained, trusted v9 EMBER bundles.
No training, network requests, or executable execution. Fail closed on schema/parity errors.
"""
import csv, os, json, math, re, zipfile
from pathlib import Path
FORMATS=('Win32','Win64','Dot_Net','APK','ELF','PDF')
ROOT=Path(os.environ.get('SENTINEL_PROJECT',r'D:\UniversalSentinel_AI' if os.name=='nt' else str(Path.home()/'UniversalSentinel_AI')))

def route(p):
    with p.open('rb') as f: h=f.read(1024)
    if h.startswith(b'\x7fELF'): return 'ELF'
    if h.startswith(b'%PDF-'): return 'PDF'
    if h.startswith(b'MZ'):
        import pefile
        pe=pefile.PE(str(p),fast_load=True)
        try:
            dirs=pe.OPTIONAL_HEADER.DATA_DIRECTORY
            if len(dirs)>14 and dirs[14].VirtualAddress and dirs[14].Size: return 'Dot_Net'
            if pe.OPTIONAL_HEADER.Magic==0x10b: return 'Win32'
            if pe.OPTIONAL_HEADER.Magic==0x20b: return 'Win64'
        finally: pe.close()
    if h.startswith(b'PK'):
        with zipfile.ZipFile(p) as z:
            if 'AndroidManifest.xml' in z.namelist():
                name=re.sub(r'^\d+_', '', p.name.lower())
                if name.startswith(('split_','config.','split.')): return None
                return 'APK'
    return None

def prob(model,X):
    import numpy as np
    est=model.named_steps['model']; transformed=model[:-1].transform(X)
    return np.clip(est.predict_proba(transformed)[:,list(est.classes_).index(1)],1e-7,1-1e-7)

def fusion_prob(spec,P):
    import numpy as np
    raw=np.column_stack([P[k] for k in spec['keys']]); kind=spec['kind']
    if kind=='RF_XGB_SoftVoting': p=raw.mean(axis=1)
    elif kind=='LGBM_CAT_WeightedVoting': p=raw@spec['weights']
    elif kind.endswith('Stacking'): p=spec['meta'].predict_proba(raw)[:,1]
    elif kind=='ACBF_AdaptiveFusion':
        q=np.column_stack([np.clip(m.predict_proba(np.log(p/(1-p)).reshape(-1,1))[:,1],1e-7,1-1e-7) for m,p in zip(spec['calibrators'],raw.T)])
        weight=spec['weights'][None,:]*(.25+2*np.abs(q-.5))**spec['param']; p=(q*weight).sum(axis=1)/weight.sum(axis=1)
    else: raise ValueError('Unknown fusion kind')
    return np.clip(p,1e-7,1-1e-7)

def predict_bundle(bundle,X):
    if 'pipeline' in bundle: return prob(bundle['pipeline'],X)
    return fusion_prob(bundle['fusion'],{k:prob(m,X) for k,m in bundle['models'].items()})

def extractor(ft):
    import thrember
    e=thrember.PEFeatureExtractor()
    if ft in ('APK','ELF','PDF'):
        e.features=e.features[:4]; e.dim=sum(f.dim for f in e.features)
    return e

def vector(e,p):
    import numpy as np
    b=p.read_bytes()
    # Same extractor object and feature ordering as the training notebook.
    v=np.asarray(e.feature_vector(b),dtype=np.float32).reshape(1,-1)
    v[~np.isfinite(v)]=np.nan
    if v.shape[1]!=e.dim: raise ValueError('Extractor output dimension mismatch')
    return v

class AI:
    def __init__(self,root=ROOT,enabled=False,xai=False):
        self.root=Path(root); self.enabled=enabled; self.xai=xai; self.loaded={}; self.errors={}; self.explained=0
    def load(self,ft):
        if ft in self.errors: raise ValueError(self.errors[ft])
        if ft in self.loaded: return self.loaded[ft]
        try:
            import joblib, numpy as np
            from importlib.metadata import version
            n='EMBER_'+ft; r=self.root/'Results_v9'/'ALL'/n; m=self.root/'Trained_Models_v9'/'ALL'/n/'BEST_validation_F1.joblib'
            schema=json.loads((r/'schema.json').read_text(encoding='utf8'))
            if schema.get('schema')!='thrember_v3' or schema.get('file_type')!=ft: raise ValueError('Training schema mismatch')
            for lib,v in schema.get('versions',{}).items():
                if version(lib)!=v: raise ValueError(f'{lib}: installed {version(lib)}, trained {v}; use original environment')
            e=extractor(ft)
            # Only deserialize the exact self-trained local model path, after opt-in.
            b=joblib.load(m)
            if b.get('schema')!=schema or b.get('input_features')!=e.dim or schema.get('feature_count')!=e.dim: raise ValueError('Bundle/extractor schema mismatch')
            pipes=[b['pipeline']] if 'pipeline' in b else list(b['models'].values())
            for pipe in pipes:
                est=pipe.named_steps['model']
                if type(est).__name__=='XGBClassifier': est.set_params(device='cpu')
            with (r/'model_comparison.csv').open(encoding='utf-8-sig',newline='') as f: best=next(csv.DictReader(f))['model']
            with np.load(r/'sampled_feature_splits.npz',allow_pickle=False) as a:
                X=a['X_test'][:32]
            with (r/(best+'_predictions.csv')).open(encoding='utf-8-sig',newline='') as f:
                import itertools
                expected=np.array([float(x['malware_probability']) for x in itertools.islice(csv.DictReader(f),len(X))])
            actual=predict_bundle(b,X)
            if len(X)==0 or actual.shape!=expected.shape or not np.allclose(actual,expected,rtol=1e-4,atol=1e-4): raise ValueError('Saved prediction parity failed; ML disabled for this format')
            self.loaded[ft]=(b,e,best); return self.loaded[ft]
        except Exception as ex:
            self.errors[ft]=str(ex); raise
    def assess(self,p,max_mb=100):
        if not self.enabled: return {'status':'off'}
        try:
            if p.stat().st_size>max_mb*2**20: return {'status':'skipped','reason':'AI size limit'}
            ft=route(p)
            if not ft: return {'status':'unsupported','reason':'No validated EMBER route (includes Mach-O, scripts, config, split APK)'}
            b,e,name=self.load(ft); x=vector(e,p); pr=float(predict_bundle(b,x)[0]); threshold=float(b.get('threshold',.5))
            if not math.isfinite(pr): raise ValueError('Nonfinite probability')
            result={'status':'evaluated','model_version':'v9/ALL','dataset':'EMBER_'+ft,'model':name,'probability':pr,'threshold':threshold,'prediction':'ML review' if pr>=threshold else 'Below ML threshold','parity':'passed on saved feature vectors; raw extraction semantics not independently validated'}
            if 'models' in b: result['member_probabilities']={k:float(prob(m,x)[0]) for k,m in b['models'].items()}
            if self.xai and pr>=threshold and self.explained<20:
                self.explained+=1
                try: result['xai']=self.explain(b,e,x,pr)
                except Exception as ex: result['xai_error']=str(ex)
            return result
        except Exception as ex: return {'status':'error','reason':str(ex)[:400]}
    def explain(self,b,e,x,pr):
        import numpy as np
        # Group replacement with fitted training medians; not SHAP or causal explanation.
        pipe=b['pipeline'] if 'pipeline' in b else next(iter(b['models'].values()))
        ref=pipe.named_steps['imputer'].statistics_; rows=[]; labels=[]; start=0
        for f in e.features:
            end=start+f.dim; q=x.copy(); q[:,start:end]=ref[start:end]; rows.append(q); labels.append(f.name); start=end
        vals=predict_bundle(b,np.vstack(rows))
        return {'method':'group replacement sensitivity (not SHAP)','groups':sorted([{'group':k,'probability_delta':float(pr-v)} for k,v in zip(labels,vals)],key=lambda r:abs(r['probability_delta']),reverse=True)}
