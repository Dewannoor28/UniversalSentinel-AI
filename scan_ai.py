"""Unified launch adapter for read-only scanning and trained models."""
import argparse, sys, os, json, tempfile, re
from pathlib import Path
import ai_engine, universal, sentinel

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,default=ai_engine.ROOT)
    p.add_argument('--trusted-local-models',action='store_true',help='Enable only your own trusted joblib models; pickle can execute code')
    p.add_argument('--xai',action='store_true',help='Group sensitivity for first 20 ML alerts per scan')
    p.add_argument('mode',choices=['check','desktop','android']); p.add_argument('args',nargs=argparse.REMAINDER)
    a=p.parse_args(); ai=ai_engine.AI(Path(os.environ.get('SENTINEL_MODEL_ROOT',str(a.project))),a.trusted_local_models,a.xai)
    if a.mode=='check':
        if not a.trusted_local_models: p.error('check requires --trusted-local-models (your own files only)')
        results={}
        for ft in ai_engine.FORMATS:
            try:
                b,e,n=ai.load(ft); results[ft]={'status':'ready for trial inference','model':n,'dimension':e.dim,'saved_vector_parity':'pass'}
            except Exception as ex: results[ft]={'status':'unavailable','reason':str(ex)}
        print(json.dumps(results,indent=2)); out=a.project/'Deployment_Audit.json'; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(results,indent=2),encoding='utf8'); print('Saved:',out)
        return 0 if all(v['status'].startswith('ready') for v in results.values()) else 2
    # Hook only in this process. scanner modules remain available for signature-only use.
    if a.mode=='desktop':
        original=universal.Scanner.scan; init=universal.Scanner.__init__
        def assess_member(data,name):
            # Only a sanitized display basename is retained for APK split routing.
            # No archive-supplied directories or executable launches.
            base=re.sub(r'[^A-Za-z0-9._-]','_',name.rsplit('/',1)[-1])[:120].rstrip('. ') or 'member.bin'
            with tempfile.TemporaryDirectory(prefix='sentinel-member-') as td:
                f=Path(td)/('000_'+base)
                f.write_bytes(data)
                return ai.assess(f,8)
        def wrap_init(self,args):
            init(self,args); self.member_ai=assess_member if ai.enabled and args.mode!='demo' else None; self.notes.append('AI: '+('trusted local EMBER models enabled; unsupported files are signature/heuristic only' if ai.enabled else 'off')); self.notes.append('ML scores are review evidence, not confirmed malware. XAI is group sensitivity, not SHAP.'); self.notes.append('Raw-file extraction parity is not independently validated.')
        def wrap(self,path):
            r=original(self,path)
            q=ai.assess(path,min(self.args.max_mb,100)) if self.args.mode!='demo' else {'status':'off in synthetic demo'}
            r['engines']['EMBER_AI']=q
            if q['status']=='evaluated':
                r['ml_score']=round(q['probability'],6)
                if q['probability']>=q['threshold']:
                    r['findings'].append(dict(name='ML review threshold',weight=25,evidence=q['dataset']+' / '+q['model'],kind='heuristic')); r['score']=min(100,r['score']+25)
                    if r['status']!='Detection': r['status']='Review'
            elif q['status'] in ('error','skipped'):
                r['warnings'].append('AI: '+q['reason']);
                if r['status']=='No indicators': r['status']='Incomplete'
            return r
        universal.Scanner.__init__=wrap_init; universal.Scanner.scan=wrap
        sys.argv=['universal.py',*a.args]; return universal.main()
    original=sentinel.Engine.scan; init=sentinel.Engine.__init__
    def wrap_init(self,args):
        init(self,args); self.notes.append('AI: '+('trusted local APK model enabled' if ai.enabled else 'off')); self.notes.append('ML review only; split APKs and unavailable AI are not treated as clean.'); self.notes.append('Raw-file extraction parity is not independently validated.')
    def wrap(self,path):
        r=original(self,path); q={'status':'off in demo'} if self.args.demo else ai.assess(path); r['engines']['EMBER_AI']=q
        if q['status']=='evaluated' and q['probability']>=q['threshold']:
            r['findings'].append(dict(id='ML_REVIEW',name='ML review threshold',weight=25,evidence=q['dataset']+' / '+q['model']+' / '+str(round(q['probability'],6)),kind='heuristic'))
        elif q['status'] in ('error','skipped','unsupported') and ai.enabled: r['warnings'].append('AI: '+q.get('reason','not evaluated'))
        return r
    sentinel.Engine.__init__=wrap_init; sentinel.Engine.scan=wrap
    sys.argv=['sentinel.py',*a.args]; return sentinel.main()
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,RuntimeError) as e: print('ERROR:',e,file=sys.stderr); sys.exit(1)
