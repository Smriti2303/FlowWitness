"""Local evidence reconciliation for automation runs. No remote job execution."""
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from collections import Counter
from datetime import datetime
import hashlib,json
from common import ROOT,read_upload,parse_table,save_run,runs,get_run,json_response,csv_response
app=FastAPI(title='FlowWitness',version='1.0.0')
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1','localhost','testserver'])
@app.middleware('http')
async def local_safety(request:Request,call_next):
    origin=request.headers.get('origin')
    if request.method not in {'GET','HEAD','OPTIONS'} and origin and origin != str(request.base_url).rstrip('/'):
        return JSONResponse({'detail':'Cross-origin requests are not permitted.'},status_code=403)
    content_length=request.headers.get('content-length','0')
    try:
        if int(content_length)>45*1024*1024:return JSONResponse({'detail':'Request exceeds 45 MB.'},status_code=413)
    except ValueError:return JSONResponse({'detail':'Invalid request size.'},status_code=400)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Cache-Control']='no-store'
    return response
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')
@app.get('/api/health')
def health():return {'status':'ok'}
def parse_manifest(b):
    try:
        m=json.loads(b)
        if not isinstance(m,dict) or not isinstance(m.get('steps'),list):raise ValueError()
        return m
    except Exception:raise HTTPException(400,'Manifest must be a JSON object containing a steps array.')
@app.get('/api/demo')
def demo(mode:str='mismatch'):
    if mode not in {'mismatch','healthy'}:raise HTTPException(400,'Choose healthy or mismatch.')
    s=(ROOT/'examples/source.csv').read_bytes(); d=(ROOT/'examples'/('output_healthy.csv' if mode=='healthy' else 'output_mismatch.csv')).read_bytes()
    m=parse_manifest((ROOT/'examples'/('run_healthy.json' if mode=='healthy' else 'run_mismatch.json')).read_bytes())
    return {'manifest':m,'source':parse_table(s,'source.csv'),'output':parse_table(d,'output.csv'),'source_hash':hashlib.sha256(s).hexdigest(),'output_hash':hashlib.sha256(d).hexdigest(),'key':'Record ID'}
@app.post('/api/upload-table')
async def upload(file:UploadFile=File(...)):
    b=await read_upload(file);return {'dataset':parse_table(b,file.filename or ''),'sha256':hashlib.sha256(b).hexdigest()}
@app.post('/api/upload-manifest')
async def upload_manifest(file:UploadFile=File(...)):return parse_manifest(await read_upload(file))
def date(s):
    try:
        t=datetime.fromisoformat(str(s).replace('Z','+00:00'))
        return t if t.tzinfo else None
    except (TypeError,ValueError):return None
def evaluate(p):
    m=p.get('manifest',{});src=p.get('source',{});out=p.get('output',{});key=p.get('key','')
    if not isinstance(m,dict) or not isinstance(m.get('steps'),list) or len(m['steps'])>150:raise HTTPException(400,'Supply a manifest with at most 150 steps.')
    a,b=src.get('rows',[]),out.get('rows',[])
    if len(a)>10000 or len(b)>10000 or key not in src.get('headers',[]) or key not in out.get('headers',[]):raise HTTPException(400,'Choose a shared ID column and files with no more than 10,000 rows.')
    sc=Counter(str(r.get(key,'')).strip() for r in a);oc=Counter(str(r.get(key,'')).strip() for r in b)
    issues=[]
    for k in sorted(set(sc)|set(oc)):
        x,y=sc[k],oc[k]
        if not k:issues.append({'key':'(blank)','expected':x,'actual':y,'issue':'Blank identifier'});continue
        if x>1:issues.append({'key':k,'expected':x,'actual':y,'issue':'Duplicate source ID'})
        if y>1:issues.append({'key':k,'expected':x,'actual':y,'issue':'Duplicate output ID'})
        if y<x:issues.append({'key':k,'expected':x,'actual':y,'issue':'Missing output record'})
        if y>x:issues.append({'key':k,'expected':x,'actual':y,'issue':'Unexpected or extra output record'})
    verified=sum(1 for k,v in sc.items() if k and v==1 and oc[k]==1)
    steps=[];prev=None; timeline_issues=0 if m['steps'] else 1; reported_fail=0
    for s in m['steps']:
        st,en=date(s.get('start')),date(s.get('end')); status=str(s.get('status','unknown')).lower()
        problems=[]
        if not st or not en:problems.append('Missing/invalid timezone-aware timestamp')
        elif en<st:problems.append('End precedes start')
        if st and prev and st<prev:problems.append('Overlapping or out-of-order step')
        if en:prev=en
        if status in {'failed','error','partial','blocked'}:reported_fail+=1
        elif status not in {'success','completed','passed','skipped'}:problems.append('Unknown step status')
        timeline_issues+=len(problems)
        steps.append({'name':str(s.get('name','Unnamed')),'status':status,'start':str(s.get('start','')),'end':str(s.get('end','')),'seconds':round((en-st).total_seconds(),2) if st and en and en>=st else None,'message':str(s.get('message','')),'problems':problems})
    def hash_status(kind):
        actual=str(p.get(kind+'_hash','') or '');declared=str(m.get(kind+'_sha256','') or '')
        return {'actual':actual,'declared':declared,'status':'Not supplied' if not declared or not actual else ('Match' if actual.lower()==declared.lower() else 'Mismatch')}
    hashes={k:hash_status(k) for k in ['source','output']}
    report=str(m.get('reported_status','unknown')).lower()
    declared=m.get('processed_records')
    count_conflict=declared is not None and (not isinstance(declared,int) or isinstance(declared,bool) or declared!=len(b))
    verdict='Mismatch' if issues or timeline_issues or reported_fail or count_conflict or any(x['status']=='Mismatch' for x in hashes.values()) or report!='success' else ('Matched records' if a else 'No input records')
    return {'run_name':str(m.get('name','Untitled run')),'reported_status':report,'verdict':verdict,'source_rows':len(a),'output_rows':len(b),'verified':verified,'coverage':round(verified/len(a)*100,2) if a else None,'missing':sum(max(v-oc[k],0) for k,v in sc.items() if k),'extra':sum(max(v-sc[k],0) for k,v in oc.items() if k),'issues':issues,'steps':steps,'timeline_issues':timeline_issues,'declared_processed':declared,'count_conflict':count_conflict,'hashes':hashes,'key':key,'scope':'Unique ID reconciliation, declared timeline and optional hash comparison. Not proof of downstream posting or semantic correctness.'}
@app.post('/api/evaluate')
def run(payload:dict):
    r=evaluate(payload);meta=save_run({'run':r['run_name'],'verdict':r['verdict'],'verified':r['verified']},r)
    return {**r,**meta}
@app.get('/api/history')
def history():return runs()
@app.get('/api/runs/{rid}/json')
def report(rid:str):return json_response(get_run(rid),'flowwitness_evidence.json')
@app.get('/api/runs/{rid}/csv')
def export(rid:str):return csv_response(get_run(rid)['issues'],['key','expected','actual','issue'],'reconciliation_exceptions.csv')
