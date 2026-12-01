#!/usr/bin/env python3
"""AndroidSentinel: authorized, read-only Android APK inventory and static triage."""
import scan_progress
import argparse
import csv
import datetime as dt
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
import zipfile
import xml.etree.ElementTree as ET

HOME = Path(__file__).resolve().parent
APK_PATH = re.compile(r'^/(?:[A-Za-z0-9_.+@~%=-]+/)*[A-Za-z0-9_.+@~%=-]+\.apk$')
def valid_apk_path(path):
    return bool(APK_PATH.fullmatch(path)) and not any(part in ('.', '..') for part in path.split('/'))


PACKAGE = re.compile(r'^[A-Za-z0-9_][A-Za-z0-9_.]*$')
ANDROID = '{http://schemas.android.com/apk/res/android}'
MAX_MEMBER = 8 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_ENTRIES = 25000
ROOT_DIRS = ['/data/app', '/system/app', '/system/priv-app', '/system_ext/app', '/system_ext/priv-app', '/product/app', '/product/priv-app', '/vendor/app', '/vendor/priv-app', '/odm/app', '/odm/priv-app']


def run(args, timeout=45):
    """No host shell: arguments are passed separately to the executable."""
    try:
        p = subprocess.run([str(x) for x in args], capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, '', str(e)


def locate_adb(explicit=None):
    if explicit:
        return explicit
    exe = 'adb.exe' if os.name == 'nt' else 'adb'
    for base in (Path(sys.executable).resolve().parent.parent / 'platform-tools', HOME / 'platform-tools', Path(os.environ.get('ANDROID_HOME', '.')) / 'platform-tools', Path(os.environ.get('ANDROID_SDK_ROOT', '.')) / 'platform-tools'):
        if (base / exe).is_file():
            return str(base / exe)
    return shutil.which(exe)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def pkg_names(output):
    return {s for line in output.splitlines() if line.startswith('package:') and PACKAGE.fullmatch(s := line[8:].strip())}


def launcher_names(output):
    return {m.group(1) for line in output.splitlines() if (m := re.fullmatch(r'\s*([\w.]+)/[\w.$]+\s*', line))}


class Device:
    def __init__(self, adb, serial=None):
        if not adb:
            raise RuntimeError('ADB not found. Install official Android SDK Platform-Tools or set --adb.')
        self.adb = adb
        rc, out, err = run([adb, 'devices', '-l'])
        if rc:
            raise RuntimeError(err or out)
        devices = [line.split()[:2] for line in out.splitlines()[1:] if len(line.split()) >= 2 and not line.startswith('*')]
        ready = [x[0] for x in devices if x[1] == 'device']
        if serial is None:
            if len(ready) != 1:
                raise RuntimeError('Connect exactly one authorized device, or specify --serial. ADB states: ' + str(devices))
            serial = ready[0]
        if serial not in ready:
            raise RuntimeError('Selected device is not authorized/online. Unlock phone and accept USB debugging prompt.')
        self.prefix = [adb, '-s', serial]
        self.serial = serial
        self.warnings = []
        self.root = False

    def shell(self, *args, timeout=45):
        return run(self.prefix + ['shell', *args], timeout)

    def query(self, *args):
        rc, out, err = self.shell(*args)
        if rc or re.search(r'(?im)^\s*(?:error:|exception|unknown command|security exception)', out):
            self.warnings.append('Query unavailable: ' + ' '.join(args) + ' (' + (err or out).strip()[:200] + ')')
            return None
        return out

    def enable_existing_root(self):
        rc, out, _ = self.shell('su', '-c', 'id', timeout=15)
        self.root = rc == 0 and 'uid=0' in out
        if not self.root:
            self.warnings.append('Existing root not authorized/available; continuing non-root.')

    def info(self):
        props = {'manufacturer':'ro.product.manufacturer','model':'ro.product.model','android':'ro.build.version.release','sdk':'ro.build.version.sdk','security_patch':'ro.build.version.security_patch','verified_boot':'ro.boot.verifiedbootstate'}
        return {k: (self.query('getprop', v) or '').strip() for k,v in props.items()} | {'existing_root_access': self.root}

    def inventory(self):
        users_raw = self.query('pm', 'list', 'users') or ''
        users = sorted({int(x) for x in re.findall(r'UserInfo\{(\d+):', users_raw)})
        if not users:
            users = [0]
            self.warnings.append('Could not enumerate users; trying user 0 only.')
        records = {}
        known_only = []
        for user in users:
            def listing(*flags):
                out = self.query('pm', 'list', 'packages', *flags, '--user', str(user))
                return None if out is None else pkg_names(out)
            installed = listing()
            if installed is None:
                continue
            known = listing('-u')
            system = listing('-s')
            disabled = listing('-d')
            launch_raw = self.query('cmd','package','query-activities','--brief','--components','--user',str(user),'-a','android.intent.action.MAIN','-c','android.intent.category.LAUNCHER')
            launch = None if launch_raw is None else launcher_names(launch_raw)
            if launch_raw is not None and not launch and 'No activities found' not in launch_raw:
                launch = None
                self.warnings.append(f'Launcher query output not recognized for user {user}.')
            if known is not None:
                known_only.extend({'package':p,'user':user} for p in sorted(known - installed))
            for p in sorted(installed):
                r = records.setdefault(p, {'package':p,'users':[],'system':None,'paths':[],'files':[],'errors':[]})
                r['users'].append({'id':user,'disabled':None if disabled is None else p in disabled,'launcher':None if launch is None else p in launch})
                if system is not None:
                    r['system'] = p in system
                raw = self.query('pm','path','--user',str(user),p)
                if raw is None:
                    raw = self.query('pm','path',p)
                paths = [line[8:].strip() for line in (raw or '').splitlines() if line.startswith('package:')]
                r['paths'] = sorted(set(r['paths'] + [x for x in paths if valid_apk_path(x)]))
                if any(not valid_apk_path(x) for x in paths):
                    r['errors'].append('One or more APK paths not supported by safe path validator.')
        apex = self.query('pm','list','packages','--apex-only')
        return list(records.values()), known_only, sorted(pkg_names(apex or '')), users

    def orphan_paths(self, existing):
        if not self.root:
            return []
        # Fixed application-code directories only; never app-private data or credentials.
        command = 'find ' + ' '.join(ROOT_DIRS) + " -type f -name '*.apk'"
        rc, out, err = self.shell('su','-c',shlex.quote(command),timeout=120)
        if rc or err.strip():
            self.warnings.append('Root APK filesystem inventory incomplete: ' + (err or out).strip()[:200])
        return sorted({p for line in out.splitlines() if valid_apk_path(p := line.strip()) and p not in existing and any(p.startswith(d + '/') for d in ROOT_DIRS)})

    def pull(self, remote, dest):
        if not valid_apk_path(remote):
            return False, 'Invalid APK path'
        dest.parent.mkdir(parents=True, exist_ok=True)
        temp = dest.with_suffix('.part')
        rc, out, err = run(self.prefix + ['pull', remote, temp], timeout=600)
        if rc == 0 and temp.is_file() and temp.stat().st_size > 0:
            temp.replace(dest)
            return True, 'adb pull'
        temp.unlink(missing_ok=True)
        if self.root and any(remote.startswith(d + '/') for d in ROOT_DIRS):
            # Existing root only; stream APK bytes to host, no device writes.
            cmd = 'cat -- ' + shlex.quote(remote)
            try:
                with temp.open('wb') as f:
                    p = subprocess.run(self.prefix + ['exec-out','su','-c',shlex.quote(cmd)], stdout=f, stderr=subprocess.PIPE, timeout=600, stdin=subprocess.DEVNULL)
                if p.returncode == 0 and temp.stat().st_size > 0 and zipfile.is_zipfile(temp):
                    temp.replace(dest)
                    return True, 'existing-root read'
                err = p.stderr.decode('utf-8','replace') or 'Root read failed or not an APK archive'
            except (OSError, subprocess.TimeoutExpired) as e:
                err = str(e)
            temp.unlink(missing_ok=True)
        return False, (err or out or 'pull failed').strip()[:400]


class Engine:
    def __init__(self, args):
        self.args = args
        self.rules = json.loads(Path(args.rules).read_text(encoding='utf-8'))
        self.hashes = {}
        for line in Path(args.hashes).read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(maxsplit=1)
            if not re.fullmatch(r'[a-fA-F0-9]{64}', parts[0]):
                raise ValueError('Invalid SHA-256 in local hash library')
            self.hashes[parts[0].lower()] = parts[1] if len(parts)>1 else 'Local blocklist match'
        self.compiled = [(r,re.compile(r['pattern'].encode(),re.I)) for r in self.rules['content_rules']]
        self.clam = shutil.which('clamscan') if args.clamav else None
        self.yara = None
        self.notes = []
        self.vt_key = os.getenv('VT_API_KEY') if args.vt else None
        self.vt_left = args.vt_limit
        self.vt_last = 0
        self.vt_cache = {}
        if args.clamav and not self.clam:
            self.notes.append('ClamAV requested but clamscan is not on PATH.')
        if args.yara:
            try:
                import yara
                self.yara = yara.compile(filepath=args.yara)
            except Exception as e:
                self.notes.append('YARA unavailable: ' + str(e))
        if args.vt and not self.vt_key:
            self.notes.append('VirusTotal requested but VT_API_KEY missing; no network requests made.')
        try:
            from androguard.core.axml import AXMLPrinter
            from loguru import logger
            logger.disable('androguard')
            self.axml = AXMLPrinter
        except ImportError:
            self.axml = None
            self.notes.append('Androguard not installed: binary Android manifests may be unavailable.')

    def vt(self, sha):
        if sha in self.vt_cache:
            return self.vt_cache[sha]
        if not self.vt_key or self.vt_left <= 0:
            return None
        delay = 16 - (time.monotonic() - self.vt_last)
        if delay > 0:
            time.sleep(delay)
        self.vt_left -= 1
        self.vt_last = time.monotonic()
        try:
            req = urllib.request.Request('https://www.virustotal.com/api/v3/files/' + sha, headers={'x-apikey':self.vt_key})
            with urllib.request.urlopen(req, timeout=20) as res:
                obj = json.load(res)['data']['attributes']
            result = {'status':'found','stats':obj.get('last_analysis_stats',{}),'last_analysis_date':obj.get('last_analysis_date')}
        except urllib.error.HTTPError as e:
            result = {'status':f'HTTP {e.code}'}
            if e.code in (401,403,429):
                self.vt_left = 0
        except Exception as e:
            result = {'status':'lookup failed: ' + type(e).__name__}
        self.vt_cache[sha] = result
        return result

    def scan(self, path):
        result = {'file':str(path),'size':path.stat().st_size,'sha256':digest(path),'findings':[],'warnings':[],'permissions':[],'manifest':'not present','entries_examined':0,'bytes_examined':0,'engines':{}}
        if self.args.clamav and not self.clam:
            result['warnings'].append('Requested ClamAV unavailable.')
        if self.args.yara and not self.yara:
            result['warnings'].append('Requested YARA unavailable.')
        seen = set()
        def hit(id, name, weight, evidence, kind='heuristic'):
            if (id,evidence) not in seen and len(result['findings']) < 150:
                seen.add((id,evidence))
                result['findings'].append(dict(id=id,name=name,weight=weight,evidence=evidence,kind=kind))
        if result['sha256'] in self.hashes:
            hit('HASH_MATCH',self.hashes[result['sha256']],100,'SHA-256 local threat library','signature')
        if self.yara:
            try:
                matches = self.yara.match(str(path),timeout=20)
                result['engines']['yara'] = 'completed'
                for m in matches:
                    hit('YARA_'+m.rule,'Custom YARA rule: '+m.rule,35,'APK container','heuristic')
            except Exception as e:
                result['warnings'].append('YARA scan failed: '+str(e))
        if self.clam:
            rc,out,err = run([self.clam,'--no-summary','--infected','--max-filesize=200M','--max-scansize=400M','--alert-exceeds-max=yes',path],timeout=180)
            result['engines']['clamav'] = rc
            if rc==1:
                if 'Heuristics.Limits.Exceeded' in out:
                    result['warnings'].append('ClamAV archive size limit exceeded.')
                if any(' FOUND' in line and 'Heuristics.Limits.Exceeded' not in line for line in out.splitlines()):
                    hit('CLAMAV','ClamAV detection',100,out.strip()[:300],'signature')
            elif rc!=0:
                result['warnings'].append('ClamAV error: '+(err or out)[:200])
        def manifest(data):
            try:
                try:
                    root = ET.fromstring(data)
                except ET.ParseError:
                    if not self.axml:
                        raise ValueError('binary XML decoder unavailable')
                    root = self.axml(data).get_xml_obj()
                    if root is None:
                        raise ValueError('binary XML decoder returned no tree')
                result['manifest'] = 'parsed'
                perms = sorted({n.get(ANDROID+'name') for n in root if n.tag in ('uses-permission','uses-permission-sdk-23') and n.get(ANDROID+'name')})
                result['permissions'] = perms
                for permission, weight in self.rules['permission_weights'].items():
                    if permission in perms:
                        hit('PERM_'+permission.split('.')[-1], 'Sensitive capability requested',weight,permission)
                app = root.find('application')
                if app is not None:
                    for attr,weight in [('debuggable',8),('usesCleartextTraffic',5)]:
                        if app.get(ANDROID+attr)=='true':
                            hit('MANIFEST_'+attr, 'Application configuration: '+attr,weight,'AndroidManifest.xml')
                    for node in app:
                        if node.tag=='service' and node.get(ANDROID+'permission')=='android.permission.BIND_ACCESSIBILITY_SERVICE':
                            hit('ACCESSIBILITY','Accessibility service declared',14,'AndroidManifest.xml')
                        if node.tag=='receiver' and node.get(ANDROID+'permission')=='android.permission.BIND_DEVICE_ADMIN':
                            hit('DEVICE_ADMIN','Device admin receiver declared',12,'AndroidManifest.xml')
                combinations = [('SMS_BOOT',{'android.permission.RECEIVE_SMS','android.permission.RECEIVE_BOOT_COMPLETED'},15),('SMS_NET',{'android.permission.READ_SMS','android.permission.INTERNET'},12)]
                for rid,required,weight in combinations:
                    if required.issubset(perms):
                        hit(rid,'Sensitive permission combination',weight,', '.join(sorted(required)))
            except Exception as e:
                result['manifest']='unparsed'
                result['warnings'].append('Manifest unavailable: '+str(e)[:160])
        def scan_zip(z, prefix='', depth=0):
            infos = z.infolist()
            if len(infos)>MAX_ENTRIES:
                result['warnings'].append('Archive entry count limit reached.')
            # Manifest and configuration first; then DEX, native libraries, assets.
            def rank(i):
                n=i.filename.lower()
                return 0 if n=='androidmanifest.xml' else 1 if n.endswith(('.xml','.json','.ini','.cfg','.conf','.properties','.yaml','.yml','.toml','.js','.html','.txt')) else 2
            for info in sorted(infos[:MAX_ENTRIES],key=rank):
                if info.is_dir():
                    continue
                if result['entries_examined'] >= MAX_ENTRIES or result['bytes_examined'] >= MAX_TOTAL:
                    result['warnings'].append('Global archive scan budget reached; partial coverage.')
                    return
                name=prefix+info.filename
                if info.flag_bits & 1 or info.file_size>MAX_MEMBER or info.file_size>MAX_TOTAL-result['bytes_examined']:
                    result['warnings'].append('Skipped encrypted/oversize member: '+name[:160])
                    continue
                if info.file_size>1024*1024 and info.file_size/max(1,info.compress_size)>200:
                    result['warnings'].append('Skipped high compression ratio member: '+name[:160])
                    continue
                try:
                    with z.open(info) as f:
                        data=f.read(MAX_MEMBER+1)
                    if len(data)>MAX_MEMBER:
                        result['warnings'].append('Member exceeded read limit: '+name[:160]); continue
                except Exception as e:
                    result['warnings'].append('Unreadable member: '+name[:160]+' '+type(e).__name__); continue
                result['entries_examined']+=1
                result['bytes_examined']+=len(data)
                if depth==0 and info.filename=='AndroidManifest.xml':
                    manifest(data)
                if data.startswith(b'dex\n') and not re.fullmatch(r'classes\d*\.dex',info.filename):
                    hit('EXTRA_DEX','DEX code in nonstandard archive location',16,name)
                if data.startswith(b'\x7fELF') and not info.filename.startswith('lib/'):
                    hit('EXTRA_ELF','Native executable in nonstandard archive location',12,name)
                if self.yara:
                    try:
                        for m in self.yara.match(data=data,timeout=3):
                            hit('YARA_'+m.rule,'Custom YARA rule: '+m.rule,35,name)
                    except Exception as e:
                        result['warnings'].append('YARA member scan failed: '+name[:100]+' '+type(e).__name__)
                for rule,pat in self.compiled:
                    if pat.search(data):
                        hit(rule['id'],rule['name'],rule['weight'],name,rule.get('kind','heuristic'))
                if data.startswith(b'PK\x03\x04'):
                    if depth>=2:
                        result['warnings'].append('Nested archive depth limit: '+name[:160]); continue
                    try:
                        with zipfile.ZipFile(io.BytesIO(data)) as inner:
                            scan_zip(inner,name+'!/',depth+1)
                    except (zipfile.BadZipFile,OSError):
                        result['warnings'].append('Unreadable nested archive: '+name[:160])
        try:
            with zipfile.ZipFile(path) as z:
                scan_zip(z)
        except (zipfile.BadZipFile,OSError,RuntimeError) as e:
            result['warnings'].append('APK archive unavailable: '+str(e))
        if len(result['findings'])>=150:
            result['warnings'].append('Finding display limit reached.')
        vt=self.vt(result['sha256'])
        if vt is not None:
            result['engines']['virustotal']=vt
            malicious=vt.get('stats',{}).get('malicious',0)
            if malicious>=3:
                hit('VT_MULTI',f'VirusTotal: {malicious} malicious votes',100,'Hash reputation only','signature')
            elif malicious:
                hit('VT_SINGLE',f'VirusTotal: {malicious} malicious vote(s)',35,'Hash reputation only')
        if result['manifest']!='parsed':
            result['warnings'].append('Manifest capabilities not fully assessed (normal for some split APKs).')
        result['warnings']=list(dict.fromkeys(result['warnings']))
        if len(result['warnings']) > 250:
            result['warnings']=result['warnings'][:250]+['Additional warnings omitted from display.']
        return result


def verdict(record):
    findings=[f for a in record['files'] for f in a['findings']]
    unique={}
    for f in findings:
        unique[f['id']]=max(unique.get(f['id'],0),f['weight'])
    score=min(100,sum(unique.values()))
    partial=bool(record['errors'] or not record['files'] or any(a['warnings'] for a in record['files']))
    if any(f['kind']=='signature' for f in findings):
        status='Detection'
    elif any(f['kind']=='test' for f in findings):
        status='Test indicator'
    elif score>=35:
        status='High review'
    elif score>=15:
        status='Review'
    elif partial:
        status='Incomplete'
    else:
        status='No indicators'
    record.update(score=score,status=status,partial=partial)
    return record


def fresh_output(base):
    base=Path(base).expanduser().resolve()
    base.mkdir(parents=True,exist_ok=True)
    stamp=dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    out=base/('scan_'+stamp)
    out.mkdir()
    return out


def csv_safe(value):
    # Avoid spreadsheet formula interpretation of untrusted text fields.
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def write_reports(out, report):
    from report_advice import export
    export(out,report)
    (out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    fields=['package','status','score','system','users','no_launcher_users','disabled_users','apk_count','partial','errors']
    with (out/'report.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for r in report['packages']:
            row=dict(package=r['package'],status=r['status'],score=r['score'],system=r['system'],users=';'.join(str(u['id']) for u in r['users']),no_launcher_users=';'.join(str(u['id']) for u in r['users'] if u['launcher'] is False),disabled_users=';'.join(str(u['id']) for u in r['users'] if u['disabled'] is True),apk_count=len(r['files']),partial=r['partial'],errors='; '.join(r['errors']))
            w.writerow({k:csv_safe(v) for k,v in row.items()})
    template=(HOME/'dashboard.html').read_text(encoding='utf-8')
    payload=json.dumps(report,ensure_ascii=True).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    (out/'dashboard.html').write_text(template.replace('__REPORT_JSON__',payload),encoding='utf-8')


def make_demo(folder):
    folder.mkdir(parents=True,exist_ok=True)
    manifest='<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="demo.sentinel"><application/></manifest>'
    with zipfile.ZipFile(folder/'normal_fixture.apk','w') as z:
        z.writestr('AndroidManifest.xml',manifest); z.writestr('assets/config.json','{"mode":"normal"}')
    with zipfile.ZipFile(folder/'test_indicator_fixture.apk','w') as z:
        z.writestr('AndroidManifest.xml',manifest); z.writestr('assets/config.json','{"marker":"ANDROID_SENTINEL_SAFE_TEST_MARKER"}')
    with zipfile.ZipFile(folder/'review_fixture.apk','w') as z:
        z.writestr('AndroidManifest.xml',manifest.replace('<application/>','<uses-permission android:name="android.permission.READ_SMS"/><uses-permission android:name="android.permission.INTERNET"/><application android:debuggable="true"/>'))
        z.writestr('assets/config.json','{"loader":"DexClassLoader", "transport":"http://example.invalid"}')
    (folder/'broken_fixture.apk').write_text('Not a real ZIP. Safe parser test.',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--device',action='store_true',help='Scan one authorized Android device')
    modes.add_argument('--folder',type=Path,help='Scan local APK folder recursively; no app execution')
    modes.add_argument('--demo',action='store_true',help='Generate and scan harmless synthetic ZIP fixtures')
    parser.add_argument('--adb'); parser.add_argument('--serial'); parser.add_argument('--root',action='store_true',help='Use pre-existing authorized su, never root a phone')
    parser.add_argument('--out',default=str(HOME/'reports')); parser.add_argument('--rules',default=str(HOME/'rules'/'rules.json')); parser.add_argument('--hashes',default=str(HOME/'rules'/'sha256.txt'))
    parser.add_argument('--clamav',action='store_true'); parser.add_argument('--yara',help='Optional trusted local YARA rules file'); parser.add_argument('--vt',action='store_true',help='Opt in to send hashes only to VirusTotal'); parser.add_argument('--vt-limit',type=int,default=4,help='Maximum new hash lookups (default 4)'); parser.add_argument('--open',action='store_true')
    args=parser.parse_args()
    if args.root and not args.device: parser.error('--root requires --device')
    if args.vt_limit<0: parser.error('--vt-limit must be nonnegative')
    engine=Engine(args)
    out=fresh_output(args.out)
    progress=scan_progress.Progress(out)
    report={'tool':'AndroidSentinel','version':'1.0 MVP','mode':'device' if args.device else 'demo' if args.demo else 'folder','created':dt.datetime.now(dt.timezone.utc).isoformat(),'device':{},'users':[],'packages':[],'known_not_installed':[],'apex_inventory_only':[],'notes':engine.notes.copy(),'rules_version':engine.rules.get('version','unknown'),'hash_library_count':len(engine.hashes),'scan_profile':{'clamav':bool(engine.clam),'yara':bool(engine.yara),'virustotal_opt_in':bool(args.vt),'vt_lookup_limit':args.vt_limit if args.vt else 0,'binary_manifest_decoder':bool(engine.axml),'member_limit_bytes':MAX_MEMBER,'archive_budget_bytes':MAX_TOTAL,'nested_depth_limit':2}}
    report['pending']=[];report['report_directory']=str(out); report['coverage']={'interrupted':False,'walk_errors':0,'skipped_paths':0,'examples':[],'discovery_complete':True}
    if args.device:
        dev=Device(locate_adb(args.adb),args.serial)
        if args.root: dev.enable_existing_root()
        report['device']=dev.info()
        records,known,apex,users=dev.inventory()
        report.update(known_not_installed=known,apex_inventory_only=apex,users=users)
        if args.root and dev.root:
            paths={p for r in records for p in r['paths']}
            for i,p in enumerate(dev.orphan_paths(paths)):
                records.append({'package':f'Filesystem APK {i+1}','users':[],'system':None,'paths':[p],'files':[],'errors':[]})
        report['notes'].extend(dev.warnings)
        report['pending']=[r['package'] for r in records]
        progress.event('scanning',0,len(records),force=True)
        for i,r in enumerate(records,1):
            if not progress.gate(i-1,len(records)):report['coverage']['interrupted']=True;break
            progress.event('scanning',i-1,len(records),r['package'])
            print(f'[{i}/{len(records)}] {r["package"]}',flush=True)
            if not r['paths']: r['errors'].append('No accessible APK path returned.')
            for j,remote in enumerate(r['paths']):
                name=f'{j:03d}_'+Path(remote).name
                dest=out/'apks'/f'{i:05d}_{r["package"].replace(" ","_")}'/name
                ok,method=dev.pull(remote,dest)
                if not ok: r['errors'].append(remote+': '+method); continue
                try:
                    a=engine.scan(dest); a['device_path']=remote; a['extraction']=method; r['files'].append(a)
                except Exception as e:
                    r['errors'].append(remote+': scan failed: '+str(e))
            report['packages'].append(verdict(r));progress.record(r)
        report['notes']=list(dict.fromkeys(report['notes']+dev.warnings))
    else:
        folder=out/'fixtures' if args.demo else args.folder
        if args.demo: make_demo(folder)
        if not folder.is_dir(): raise RuntimeError('APK folder not found: '+str(folder))
        from universal import walk
        progress.event('discovering',force=True)
        paths=[]
        for n,p in enumerate(walk([folder],[] if args.demo else [Path(args.out).resolve()],report['coverage']),1):
            if p.suffix.lower()=='.apk': paths.append(p)
            if n%100==0:
                progress.event('discovering',len(paths),path=p)
                if not progress.gate():report['coverage'].update(interrupted=True,discovery_complete=False);break
        paths.sort()
        report['pending']=[str(p) for p in paths]
        progress.event('scanning',0,len(paths),force=True)
        for i,path in enumerate(paths,1):
            if report['coverage']['interrupted'] or not progress.gate(i-1,len(paths)):report['coverage']['interrupted']=True;break
            progress.event('scanning',i-1,len(paths),path)
            print(f'[{i}/{len(paths)}] {path.name}',flush=True)
            r={'package':path.name,'users':[],'system':None,'paths':[str(path)],'files':[],'errors':[]}
            try: r['files'].append(engine.scan(path))
            except Exception as e: r['errors'].append(str(e))
            report['packages'].append(verdict(r));progress.record(r)
        if args.demo: report['notes'].append('DEMO ONLY: synthetic ZIP fixtures, not installable Android apps or real malware.')
    total=len(report['pending']);done=len(report['packages']);report['pending']=report['pending'][done:]
    report['coverage'].update(discovered_files=total,processed_files=done,pending_files=len(report['pending']),elapsed_seconds=round(time.monotonic()-progress.start,2),**progress.counts)
    progress.event('reporting',done,total,force=True)
    scan_progress.export_coverage(out,report);write_reports(out,report)
    progress.event('stopped' if report['coverage']['interrupted'] else 'finished',done,total,force=True)
    print('Report:',out/'dashboard.html',flush=True)
    if args.open: webbrowser.open((out/'dashboard.html').as_uri())
    return 130 if report['coverage']['interrupted'] else 0


if __name__=='__main__':
    try: sys.exit(main())
    except (RuntimeError,ValueError,OSError) as e:
        print('ERROR:',e,file=sys.stderr); sys.exit(1)
    except KeyboardInterrupt:
        print('\nScan interrupted; previously extracted APKs and periodic reports remain.',file=sys.stderr); sys.exit(130)
