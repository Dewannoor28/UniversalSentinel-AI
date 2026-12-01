#!/usr/bin/env python3
"""UniversalSentinel: local, read-only endpoint file triage. Python 3.10+."""
import argparse, collections, csv, datetime, hashlib, io, json, math, os, platform, re, shutil, stat, subprocess, sys, time, webbrowser, zipfile
from pathlib import Path
import sentinel
import scan_progress
HOME=Path(__file__).resolve().parent
MARKER=b'UNIVERSALSENTINEL_HARMLESS_TEST_MARKER'
LIMIT=8*1024*1024
ARCHIVE_BUDGET=32*1024*1024
RULES=[('Encoded command reference',rb'(?i)(?:powershell(?:\.exe)?[^\r\n]{0,100}-(?:enc|encodedcommand)\b)',15),('Dynamic execution reference',rb'(?i)\b(?:eval|exec)\s*\(',5),('Accessibility service reference',rb'BIND_ACCESSIBILITY_SERVICE',8),('Dynamic Android code loading',rb'DexClassLoader',12),('Native injection API reference',rb'(?i)\b(?:WriteProcessMemory|CreateRemoteThread|ptrace)\b',12)]
PATTERNS=[(n,re.compile(p),w) for n,p,w in RULES]

def command(args, timeout=30):
    return sentinel.run(args,timeout)

def roots_for(mode):
    h=Path.home(); s=platform.system(); env=os.environ
    if s=='Windows':
        system=Path(env.get('SystemRoot',r'C:\Windows')); drive=Path(env.get('SystemDrive','C:')+'\\')
        browser=[h/'AppData/Local/Google/Chrome/User Data',h/'AppData/Local/Microsoft/Edge/User Data',h/'AppData/Roaming/Mozilla/Firefox/Profiles',h/'AppData/Local/BraveSoftware/Brave-Browser/User Data']
        startup=[h/'AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup',Path(env.get('ProgramData',r'C:\ProgramData'))/'Microsoft/Windows/Start Menu/Programs/Startup']
        installed=[Path(env[k]) for k in ('ProgramFiles','ProgramFiles(x86)','ProgramData','LOCALAPPDATA','APPDATA') if env.get(k)]
        quick=[h/'Downloads',h/'Desktop',h/'AppData/Local/Temp',*startup]; full=[drive]
        deep=[*quick,*installed,system,*browser]
    elif s=='Darwin':
        browser=[h/'Library/Application Support/Google/Chrome',h/'Library/Application Support/Firefox/Profiles',h/'Library/Application Support/Microsoft Edge',h/'Library/Safari/Extensions',h/'Library/Application Support/BraveSoftware/Brave-Browser']
        startup=[h/'Library/LaunchAgents',Path('/Library/LaunchAgents'),Path('/Library/LaunchDaemons')]
        installed=[Path('/Applications'),Path('/System/Applications'),h/'Applications',Path('/usr/local'),Path('/opt/homebrew')]
        quick=[h/'Downloads',h/'Desktop',*startup]; full=[Path('/')]; deep=[*quick,*installed,*browser,h/'Library/Application Support']
    else:
        browser=[h/'.config/google-chrome',h/'.config/chromium',h/'.mozilla/firefox',h/'.config/microsoft-edge',h/'.config/BraveSoftware/Brave-Browser']
        startup=[h/'.config/autostart',h/'.config/systemd/user',Path('/etc/systemd/system'),Path('/etc/xdg/autostart'),Path('/etc/cron.d')]
        installed=[Path('/usr/bin'),Path('/usr/lib'),Path('/usr/local'),Path('/opt'),h/'.local/bin',Path('/var/lib/flatpak'),h/'.local/share/flatpak',Path('/snap')]
        quick=[h/'Downloads',h/'Desktop',h/'.local/bin',*startup]; full=[Path('/')]; deep=[*quick,*installed,*browser,Path('/etc'),h/'.config']
    return {'quick':quick,'full':full,'deep':deep,'browser':browser,'startup':startup}[mode]

def inventory():
    s=platform.system(); result={}; notes=[]
    cmds=[]
    if s=='Windows':
        for key in [r'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',r'HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',r'HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall']:
            cmds.append(('Registry installed software: '+key,['reg','query',key,'/s','/v','DisplayName']))
        cmds.append(('Processes',['tasklist','/FO','CSV','/NH']))
    elif s=='Darwin': cmds=[('Installed application inventory',['system_profiler','SPApplicationsDataType','-json']),('Processes',['ps','-axo','pid,comm'])]
    else:
        if shutil.which('dpkg-query'): cmds.append(('Debian packages',['dpkg-query','-W','-f=${Package} ${Version}\n']))
        if shutil.which('rpm'): cmds.append(('RPM packages',['rpm','-qa']))
        if shutil.which('pacman'): cmds.append(('Arch packages',['pacman','-Q']))
        if shutil.which('flatpak'): cmds.append(('Flatpak applications',['flatpak','list','--app']))
        cmds.append(('Processes',['ps','-eo','pid,comm']))
    for label,args in cmds:
        rc,out,err=command(args,45)
        if rc==0: result[label]=out[:300000]; notes.extend([label+' truncated'] if len(out)>300000 else [])
        else: notes.append(label+' unavailable: '+(err or out)[:150])
    return result,notes

def walk(roots, excluded, coverage):
    seen=set(); skip_names={'/proc','/sys','/dev','/run','/System/Volumes','/Volumes','/mnt','/media'}
    def rejected(p):
        if str(p) in skip_names: return 'Virtual or mounted system path excluded'
        try:
            st=p.lstat()
            if stat.S_ISLNK(st.st_mode) or (hasattr(p,'is_junction') and p.is_junction()): return 'Symlink or junction not followed'
            if os.name=='nt' and getattr(st,'st_file_attributes',0)&0x400: return 'Reparse point not followed'
        except OSError as e: return 'Cannot access metadata: '+str(e)
        if any(p==x or x in p.parents for x in excluded): return 'Configured project/report exclusion'
        return None
    def skip(p,reason):
        coverage['skipped_paths']+=1; coverage.setdefault('issues',[]).append(dict(path=str(p),status='Skipped',reason=reason))
    def issue(p,e):
        coverage['walk_errors']+=1
        coverage.setdefault('issues',[]).append(dict(path=str(p),status='Access error',reason=str(e)))
        if len(coverage['examples'])<60: coverage['examples'].append(str(p)+': '+str(e))
    def err(e): issue(getattr(e,'filename','?'),e)
    for raw in roots:
        p=Path(os.path.abspath(raw))
        if not p.exists(): issue(p,'missing or inaccessible'); continue
        reason=rejected(p)
        if reason: skip(p,reason); continue
        def offer(q):
            reason=rejected(q)
            if reason: skip(q,reason); return
            try:
                st=q.stat(follow_symlinks=False)
                if not stat.S_ISREG(st.st_mode): skip(q,'Not a regular file'); return
                k=os.path.normcase(str(q))
                if k not in seen: seen.add(k); yield q
            except OSError as e: issue(q,e)
        if p.is_file(): yield from offer(p); continue
        for base,dirs,files in os.walk(p,followlinks=False,onerror=err):
            b=Path(base); kept=[]
            for d in sorted(dirs):
                reason=rejected(b/d)
                if reason: skip(b/d,reason)
                else: kept.append(d)
            dirs[:]=kept
            for f in sorted(files): yield from offer(b/f)

def file_type(data,p):
    if data.startswith(b'MZ'): return 'PE / Windows executable'
    if data.startswith(b'\x7fELF'): return 'ELF / Unix executable'
    if data[:4] in [bytes.fromhex(x) for x in ('feedface','cefaedfe','feedfacf','cffaedfe','cafebabe','bebafeca')]: return 'Mach-O / fat / Java magic'
    if data.startswith(b'dex\n'): return 'Android DEX'
    if data.startswith(b'PK\x03\x04'): return 'APK' if p.suffix.lower()=='.apk' else 'ZIP container'
    if data.startswith(b'%PDF'): return 'PDF'
    if data.startswith(b'#!'): return 'Script'
    if p.suffix.lower() in ('.json','.xml','.ini','.conf','.cfg','.plist','.yaml','.yml','.toml','.properties'): return 'Configuration'
    return 'Other'

def features(sample,size):
    counts=collections.Counter(sample); n=max(1,len(sample))
    entropy=-sum((v/n)*math.log2(v/n) for v in counts.values())
    return [math.log1p(size),entropy,sum(32<=x<=126 for x in sample)/n, sample.count(0)/n, float(sample.startswith(b'MZ')),float(sample.startswith(b'\x7fELF')),float(sample.startswith(b'PK')),float(sample.startswith(b'dex\n')),sum(bool(p.search(sample)) for _,p,_ in PATTERNS)]

class Scanner:
    def __init__(self,args):
        self.args=args; self.notes=[]; self.hashes={}; self.yara=None; self.model=None
        for line in Path(args.hashes).read_text(encoding='utf8').splitlines():
            if not line.strip() or line.lstrip().startswith('#'): continue
            a,*b=line.split(maxsplit=1)
            if not re.fullmatch(r'[0-9a-fA-F]{64}',a): raise ValueError('Invalid hash entry')
            self.hashes[a.lower()]=b[0] if b else 'Local hash match'
        self.clam=shutil.which('clamscan') if args.clamav else None
        if args.clamav and not self.clam: self.notes.append('ClamAV unavailable; install and update before use.')
        if args.yara:
            try:
                import yara
                self.yara=yara.compile(filepath=str(args.yara))
            except Exception as e: self.notes.append('YARA unavailable: '+str(e))
        if args.model:
            try:
                import joblib
                self.model=joblib.load(args.model) # trusted locally trained model only
                if list(self.model.classes_)!=[0,1]: raise ValueError('Expected classes 0,1')
            except Exception as e: self.model=None; self.notes.append('ML unavailable: '+str(e))
        self.android=None
        if args.vt or args.apk_manifest:
            import types
            self.android=sentinel.Engine(types.SimpleNamespace(rules=HOME/'rules/rules.json',hashes=args.hashes,clamav=False,yara=None,vt=args.vt,vt_limit=args.vt_limit))
            self.notes+=self.android.notes
        if not self.hashes: self.notes.append('Local threat hash library is empty; add verified SHA-256 indicators.')
        if not self.clam: self.notes.append('No active general antivirus engine; heuristic coverage only plus configured optional engines.')
    def scan(self,p):
        r={'path':str(p),'type':'Unknown','size':0,'sha256':'','status':'Incomplete','score':0,'findings':[],'warnings':[],'engines':{},'hidden':any(part.startswith('.') for part in p.parts),'ml_score':None}
        if os.name=='nt':
            try: r['hidden']|=bool(getattr(p.stat(),'st_file_attributes',0)&2)
            except OSError: pass
        seen=set(); budget=[ARCHIVE_BUDGET,0]
        def hit(name,weight,where,kind='heuristic'):
            key=(name,where)
            if key not in seen and len(r['findings'])<100:
                seen.add(key); r['findings'].append({'name':name,'weight':weight,'evidence':where,'kind':kind})
        def warn(s):
            if len(r['warnings'])<80: r['warnings'].append(s)
        def content(data,where):
            if MARKER in data: hit('Harmless test marker',0,where,'test')
            for name,pat,w in PATTERNS:
                if pat.search(data): hit(name,w,where)
            if self.yara and where!='raw file':
                try:
                    for m in self.yara.match(data=data,timeout=3): hit('YARA: '+m.rule,25,where)
                except Exception as e: warn('YARA member: '+str(e))
        members=r['archive_members']=[]
        member_ai=getattr(self,'member_ai',None)
        ai_calls=0
        def archive(source,where,depth=0):
            nonlocal ai_calls
            try:
                with zipfile.ZipFile(source) as z:
                    for x in z.infolist():
                        if x.is_dir(): continue
                        budget[1]+=1
                        if budget[1]>2000:
                            warn('Archive entry limit exceeded: remaining members unscanned'); return
                        label=where+'!'+x.filename[:200]
                        m={'path':str(p)+'!'+label,'archive_member':True,'member_name':x.filename[:200],
                           'type':'Unknown','size':x.file_size,'sha256':'','status':'Incomplete','score':0,
                           'findings':[],'warnings':[],'engines':{},'ml_score':None}
                        members.append(m)
                        def mh(name,weight,kind='heuristic',evidence=None):
                            m['findings'].append(dict(name=name,weight=weight,kind=kind,evidence=evidence or label))
                            hit(name,weight,label,kind)
                        def mw(reason):
                            m['warnings'].append(reason);warn(label+': '+reason)
                        name=x.filename.replace('\\','/')
                        if name.startswith('/') or re.match(r'^[A-Za-z]:',name) or '..' in name.split('/') or stat.S_ISLNK(x.external_attr>>16):
                            mh('Unsafe archive member path or link',15)
                        if budget[0]<=0 or x.flag_bits&1 or x.file_size>min(LIMIT,budget[0]) or (x.file_size>1024*1024 and x.file_size/max(1,x.compress_size)>200):
                            mw('Skipped encrypted, oversized or expansion-limited member')
                            continue
                        try:
                            with z.open(x) as f: data=f.read(min(LIMIT,budget[0])+1)
                            if len(data)>min(LIMIT,budget[0]):
                                budget[0]=0;mw('Archive read limit');continue
                        except Exception as e:
                            mw('Member read error: '+str(e)[:180]);continue
                        budget[0]-=len(data)
                        m['sha256']=hashlib.sha256(data).hexdigest()
                        m['type']=file_type(data[:65536],Path(name.rsplit('/',1)[-1] or 'member'))
                        if m['sha256'] in self.hashes:
                            mh(self.hashes[m['sha256']],100,'signature')
                        if MARKER in data: mh('Harmless test marker',0,'test')
                        for rule,pat,w in PATTERNS:
                            if pat.search(data): mh(rule,w)
                        if self.yara:
                            try:
                                for match in self.yara.match(data=data,timeout=3): mh('YARA: '+match.rule,25)
                            except Exception as e: mw('YARA member: '+str(e)[:180])
                        # Model callback only receives bounded bytes; never extract to archive-controlled paths.
                        if member_ai:
                            candidate=data.startswith((b'MZ',b'\x7fELF',b'%PDF-',b'PK\x03\x04'))
                            if candidate and ai_calls>=64:
                                q={'status':'skipped','reason':'Per-archive AI attempt budget (64)'}
                            elif candidate:
                                ai_calls+=1
                                try:q=member_ai(data,name)
                                except Exception as e:q={'status':'error','reason':str(e)[:200]}
                            else:q={'status':'unsupported','reason':'No supported file signature'}
                            m['engines']['EMBER_AI']=q
                            if q['status']=='evaluated':
                                m['ml_score']=round(q['probability'],6)
                                if q['probability']>=q['threshold']:
                                    mh('ML archive member review threshold',25,evidence=label+' | '+q.get('dataset','')+' / '+q.get('model',''))
                            elif q['status'] in ('error','skipped'):
                                mw('AI: '+q.get('reason','unavailable'))
                        if data.startswith(b'PK\x03\x04'):
                            if depth<2: archive(io.BytesIO(data),label,depth+1)
                            else: mw('Nested archive depth limit')
                        m['score']=min(100,sum({f['name']:f['weight'] for f in m['findings']}.values()))
                        kinds={f['kind'] for f in m['findings']}
                        m['status']='Detection' if 'signature' in kinds else 'Review' if m['score']>=15 else 'Test marker' if 'test' in kinds else 'Incomplete' if m['warnings'] else 'Review' if m['findings'] else 'No indicators'
            except Exception as e: warn('Archive parse error: '+str(e)[:180])
        try:
            st=p.stat(); r['size']=st.st_size
            if st.st_size>self.args.max_mb*1024*1024: warn('File exceeds configured size limit'); return r
            h=hashlib.sha256(); sample=b''; tail=b''
            with p.open('rb') as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):
                    h.update(chunk)
                    if len(sample)<65536: sample=(sample+chunk)[:65536]
                    # All raw bytes scanned; carry overlap for patterns crossing chunks.
                    content(tail+chunk,'raw file'); tail=chunk[-512:]
            r['sha256']=h.hexdigest(); r['type']=file_type(sample,p)
            if r['sha256'] in self.hashes: hit(self.hashes[r['sha256']],100,'SHA-256 local library','signature')
            if sample.startswith(b'PK\x03\x04') or p.suffix.lower() in ('.zip','.apk','.jar','.docx','.xlsx','.pptx','.xpi','.ipa'): archive(p,'archive')
            if self.yara:
                try:
                    for m in self.yara.match(str(p),timeout=15): hit('YARA: '+m.rule,25,'whole file')
                    r['engines']['yara']='completed'
                except Exception as e: warn('YARA: '+str(e))
            if self.clam:
                rc,out,err=command([self.clam,'--no-summary','--infected','--max-filesize=200M','--max-scansize=400M','--alert-exceeds-max=yes',str(p)],180)
                r['engines']['clamav']=rc
                if rc==1:
                    for line in out.splitlines():
                        if ' FOUND' in line:
                            if 'Heuristics.Limits.Exceeded' in line: warn('ClamAV scan limit')
                            else: hit('ClamAV detection',100,line[:350],'signature')
                    if not any(' FOUND' in l for l in out.splitlines()): warn('ClamAV returned detection code without parseable result')
                elif rc!=0: warn('ClamAV error: '+(err or out)[:180])
            elif self.args.clamav: warn('Requested ClamAV not available')
            if self.args.yara and not self.yara: warn('Requested YARA unavailable')
            if self.model:
                try:
                    r['ml_score']=round(float(self.model.predict_proba([features(sample,st.st_size)])[0][1]),4)
                    if r['ml_score']>=.85: hit('ML model review threshold',25,'Locally trained classifier (not proof)')
                except Exception as e: warn('ML error: '+str(e))
            elif self.args.model: warn('Requested ML unavailable')
            if self.android and self.args.apk_manifest and p.suffix.lower()=='.apk':
                a=self.android.scan(p); r['engines']['android_manifest']=a['manifest']
                for x in a['findings']: hit(x['name'],x['weight'],x['evidence'],x['kind'])
                for w in a['warnings']: warn(w)
            if self.android and self.args.vt:
                vt=self.android.vt(r['sha256']); r['engines']['vt']=vt or 'not looked up (limit/key)'
                if vt and vt.get('status')=='found' and vt.get('stats',{}).get('malicious',0)>0: hit('VirusTotal malicious engine reports',35,str(vt['stats']),'reputation')
            if p.stat().st_mtime_ns!=st.st_mtime_ns or p.stat().st_size!=st.st_size: warn('File changed while scanning')
        except Exception as e: warn('File scan error: '+str(e)[:200])
        r['score']=min(100,sum({x['name']:x['weight'] for x in r['findings']}.values()))
        kinds={x['kind'] for x in r['findings']}
        r['status']='Detection' if 'signature' in kinds else 'Review' if r['score']>=15 else 'Test marker' if 'test' in kinds else 'Incomplete' if r['warnings'] else 'Review' if r['findings'] else 'No indicators'
        # Preserve member evidence even when the compact parent finding/warning list is capped.
        if any(m['status']=='Detection' for m in members):
            r['status']='Detection';r['score']=100
            if not any(f['kind']=='signature' for f in r['findings']):
                r['findings'].append(dict(name='Archive member signature match',weight=100,kind='signature',evidence='See individual archive member records'))
        elif any(m['status']=='Review' for m in members) and r['status']!='Detection':
            r['status']='Review'
        elif any(m['status']=='Incomplete' for m in members) and r['status']=='No indicators':
            r['status']='Incomplete'
        return r

def report(out,data):
    from report_advice import export
    export(out,data)
    (out/'report.json').write_text(json.dumps(data,ensure_ascii=True,indent=2),encoding='utf8')
    fields=['path','type','status','score','size','sha256','hidden','ml_score','warnings']
    with (out/'report.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fields); w.writeheader()
        for r in data['files']: w.writerow({k:sentinel.csv_safe('; '.join(r[k]) if k=='warnings' else r[k]) for k in fields})
    payload=json.dumps(data,ensure_ascii=True).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    (out/'dashboard.html').write_text((HOME/'universal_dashboard.html').read_text(encoding='utf8').replace('__DATA__',payload),encoding='utf8')

def demo(folder):
    folder.mkdir(); (folder/'normal.txt').write_text('Plain harmless example.'); (folder/'.hidden-config.json').write_text('{"marker":"UNIVERSALSENTINEL_HARMLESS_TEST_MARKER"}')
    with zipfile.ZipFile(folder/'review.zip','w') as z: z.writestr('config.txt','DexClassLoader WriteProcessMemory')
    (folder/'broken.apk').write_text('invalid archive'); (folder/'local-hash-demo.txt').write_text('Harmless hash matching example.')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mode',choices=['quick','full','deep','browser','startup','folder','demo','inventory']); p.add_argument('--path',action='append',type=Path); p.add_argument('--out',type=Path,default=HOME/'universal_reports'); p.add_argument('--max-files',type=int,default=None,help='0 = no file-count limit; default unlimited for full/folder, 10000 otherwise'); p.add_argument('--max-mb',type=int,default=200); p.add_argument('--hashes',type=Path,default=HOME/'rules/sha256.txt'); p.add_argument('--clamav',action='store_true'); p.add_argument('--yara',type=Path); p.add_argument('--model',type=Path,help='Trusted local model only'); p.add_argument('--vt',action='store_true',help='Opt in to external hash lookups'); p.add_argument('--vt-limit',type=int,default=4); p.add_argument('--apk-manifest',action='store_true'); p.add_argument('--open',action='store_true'); a=p.parse_args()
    if a.max_files is None: a.max_files=0 if a.mode in ('full','folder','deep') else 10000
    if a.max_files<0 or a.max_mb<1 or a.vt_limit<0: p.error('Limits must be positive (VT may be zero)')
    if a.mode=='folder' and not a.path: p.error('folder requires --path')
    if a.path and a.mode!='folder': p.error('--path requires folder mode')
    out=sentinel.fresh_output(str(a.out)); progress=scan_progress.Progress(out); sc=Scanner(a); coverage={'walk_errors':0,'skipped_paths':0,'examples':[],'file_limit_reached':False,'interrupted':False}; data={'tool':'UniversalSentinel','mode':a.mode,'platform':platform.system()+' '+platform.release(),'created':datetime.datetime.now(datetime.timezone.utc).isoformat(),'roots':[],'notes':sc.notes,'coverage':coverage,'files':[],'inventory':{},'engines':{'hash_entries':len(sc.hashes),'clamav':bool(sc.clam),'yara':bool(sc.yara),'ml':bool(sc.model),'vt_opt_in':a.vt,'max_files':a.max_files,'max_file_mb':a.max_mb}}
    if a.mode=='demo':
        folder=out/'fixtures'; demo(folder); roots=[folder]; sc.hashes[sentinel.digest(folder/'local-hash-demo.txt')]='Synthetic demo hash match'; data['notes'].append('DEMO ONLY: all files harmless; synthetic hash match is not real malware.'); data['engines']['hash_entries']=len(sc.hashes)
    elif a.mode=='inventory': roots=[]
    else: roots=a.path if a.mode=='folder' else roots_for(a.mode)
    if a.mode=='inventory': data['inventory'],notes=inventory(); data['notes']+=notes
    else: data['notes'].append('Software/process inventory is available as a separate scan mode.')
    data['notes'].append('Read-only file triage; process and package lists are inventory only, not memory or behavior scanning. Symlinks, reparse points, virtual filesystems and configured exclusions skipped. No root escalation.')
    data['roots']=[str(x) for x in roots]
    paths=[]; data['pending']=[]; data['report_directory']=str(out); discovery_complete=False
    try:
        progress.event('discovering',force=True)
        for f in walk(roots, [] if a.mode=='demo' else [a.out.resolve(),HOME/'reports',Path(os.environ.get('SENTINEL_MODEL_ROOT',str(HOME/'unused-model-pack'))).resolve(),Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'Datasets',Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'Trained_Models_v5',Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'Trained_Models_v9',Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'Results_v9',Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'env_v5',Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'Scan_Reports_v9',Path(os.environ.get('SENTINEL_PROJECT',str(HOME.parent))).resolve()/'Scan_Reports_v10'],coverage):
            paths.append(f)
            if len(paths)%100==0:
                progress.event('discovering',len(paths),path=f)
                if not progress.gate():coverage['interrupted']=True;break
        else: discovery_complete=True
        with (out/'discovered_paths.jsonl').open('w',encoding='utf8') as f:
            for path in paths: f.write(json.dumps(str(path),ensure_ascii=True)+'\n')
        total=len(paths); coverage['discovered_files']=total; coverage['discovery_complete']=discovery_complete
        if a.mode in ('quick','deep','browser','startup'):
            # Prioritize security-relevant files; still enumerate and account for every discovered path.
            priority={'.exe','.dll','.apk','.msi','.sys','.scr','.bat','.cmd','.ps1','.sh','.jar','.so','.dylib','.pdf'}
            paths.sort(key=lambda f:(f.suffix.lower() not in priority,))
        cap=min(total,a.max_files) if a.max_files else total
        coverage['file_limit_reached']=cap<total
        progress.event('scanning',0,total,force=True)
        if not coverage['interrupted']:
            for f in paths[:cap]:
                if not progress.gate(len(data['files']),total):coverage['interrupted']=True;break
                progress.event('scanning',len(data['files']),total,f)
                r=sc.scan(f); data['files'].append(r);progress.record(r)
    except KeyboardInterrupt: coverage['interrupted']=True
    finally:
        data['pending']=[str(f) for f in paths[len(data['files']):]]
        coverage.update(discovered_files=len(paths),discovery_complete=discovery_complete,processed_files=len(data['files']),pending_files=len(data['pending']),elapsed_seconds=round(time.monotonic()-progress.start,2),**progress.counts)
        progress.event('reporting',len(data['files']),len(paths),force=True)
        scan_progress.export_coverage(out,data);report(out,data)
        progress.event('stopped' if coverage['interrupted'] else 'finished',len(data['files']),len(paths),force=True)
        print('Dashboard:',out/'dashboard.html',flush=True)
    if a.open: webbrowser.open((out/'dashboard.html').as_uri())
    return 130 if coverage['interrupted'] else 0
if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError,RuntimeError) as e: print('ERROR:',e,file=sys.stderr); sys.exit(1)
