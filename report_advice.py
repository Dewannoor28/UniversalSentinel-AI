"""Evidence-based, read-only recommendations. Never deletes files."""
import csv
from pathlib import Path

def entries(data):
    for r in data.get('files', []):
        yield r
        yield from r.get('archive_members',[])
    yield from data.get('packages', [])

def target(record):
    return str(record.get('path') or record.get('package') or record.get('device_path') or record.get('file') or '(unknown)')

def assess(record, demo=False):
    parts=record.get('files',[record])
    findings=[f for r in parts for f in r.get('findings',[])]
    warnings=list(record.get('errors',[]))
    warnings.extend(str(w) for r in parts for w in r.get('warnings',[]))
    if record.get('partial') and not warnings: warnings.append('Package coverage incomplete.')
    models=[r.get('engines',{}).get('EMBER_AI',{}) for r in parts]
    evaluated=[m for m in models if m.get('status')=='evaluated']
    alerts=[m for m in evaluated if m.get('probability',0)>=m.get('threshold',1)]
    vt=[p.get('engines',{}).get('VirusTotal',{}) for p in parts]
    vt_alert=any(v.get('status')=='found' and (v.get('stats',{}).get('malicious',0) or v.get('stats',{}).get('suspicious',0)) for v in vt)
    signatures=[f for f in findings if f.get('kind')=='signature']
    tests=[f for f in findings if f.get('kind')=='test']
    indicators=[f for f in findings if f.get('kind') not in ('test','signature')]
    hidden=bool(record.get('hidden') or any(u.get('launcher') is False for u in record.get('users',[])))
    explanations=[]
    if demo:
        level='Demo'; action='No removal'; reason='Harmless synthetic demonstration; results are not real malware detections.'
    elif signatures:
        level='High priority'; action='Isolate / verify before removal'; reason='A configured signature source matched. Verify the source and use trusted security software or IT support before quarantine or removal.'
    elif vt_alert or alerts or indicators or 'review' in record.get('status','').lower():
        level='Review'; action='Do not run; investigate'; reason='Model, static indicators or external reputation triggered review. This is not proof of malware; verify publisher, origin and independent security results.'
    elif tests:
        level='Test'; action='No removal'; reason='Harmless test indicator.'
    elif warnings or record.get('status')=='Incomplete' or any(m.get('status') in ('error','skipped') for m in models):
        level='Incomplete'; action='Rescan / resolve coverage'; reason='Some inspection was unavailable or incomplete. Do not treat this result as clean.'
    else:
        level='No indicators'; action='Keep / routine monitoring'; reason='No configured indicators triggered in completed checks. This does not establish safety.'
    if not demo and (signatures or alerts or indicators):
        if record.get('system') is True:
            reason+=' System application: never remove system components manually.'
        else:
            reason+=' Remove only a verified unwanted file or app using approved quarantine/uninstall tools; do not delete OS files manually.'
    if record.get('archive_member') and level in ('High priority','Review'):
        reason+=' This is a member inside an archive: avoid extracting or opening it; verify the containing archive before any approved action.'
    if record.get('archive_members'):
        explanations.append('Archive members recorded: '+str(len(record['archive_members']))+'; select individual member rows for hashes, evidence and AI results.')
    if warnings and level!='Incomplete': reason+=' Coverage warnings also apply.'
    if hidden: reason+=' Hidden/no-launcher metadata alone is not a malware indicator.'
    for f in findings:
        name=str(f.get('name','Indicator')); evidence=str(f.get('evidence',''))
        explanations.append(name+(' — '+evidence if evidence else ''))
    for v in vt:
        if v.get('status')=='found':explanations.append('VirusTotal reputation: '+str(v.get('stats',{}))+' | date (Unix): '+str(v.get('last_analysis_date','unknown'))+(' | cached' if v.get('cached') else ''))
        elif v.get('status'):explanations.append('VirusTotal: '+str(v['status'])+' — not a benign verdict')
    for m in models:
        if m.get('status')=='evaluated':
            explanations.append('AI: {} / {} | score {:.2%} | threshold {:.2%} | {}'.format(m.get('dataset',''),m.get('model',''),m.get('probability',0),m.get('threshold',0),m.get('prediction','')))
            if m.get('parity'): explanations.append(str(m['parity']))
            for g in m.get('xai',{}).get('groups',[])[:5]:
                explanations.append('XAI group sensitivity: {} ({:+.4f})'.format(g.get('group',''),g.get('probability_delta',0)))
            if m.get('xai_error'): explanations.append('XAI unavailable: '+str(m['xai_error']))
        elif m.get('status') and m.get('status')!='off':
            explanations.append('AI '+str(m['status'])+': '+str(m.get('reason','')))
    if not evaluated: explanations.append('No trained-model result for this item. Advice uses available static evidence only.')
    return dict(priority=level,action=action,reason=reason,ai_evaluated=bool(evaluated),
                evidence=explanations,warnings=warnings)

def annotate(data):
    for r in entries(data):
        r['recommendation']=assess(r,data.get('mode')=='demo')

def export(out,data):
    annotate(data)
    from scan_progress import safe
    with (Path(out)/'recommendations.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['path_or_package','status','priority','action','reason','ai_evaluated','evidence','warnings'])
        for r in entries(data):
            a=r['recommendation']
            w.writerow([safe(x) for x in (target(r),r.get('status',''),a['priority'],a['action'],a['reason'],a['ai_evaluated'],' | '.join(a['evidence']),' | '.join(a['warnings']))])
