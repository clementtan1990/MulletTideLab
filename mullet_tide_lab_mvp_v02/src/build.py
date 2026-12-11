import csv,json,datetime as d,math,urllib.request,os,hashlib,base64
from pathlib import Path
from bisect import bisect_right
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; TZ=d.timezone(d.timedelta(hours=8))
def read(n):
 with (DATA/n).open() as f:return list(csv.DictReader(f))
def dt(s):return d.datetime.fromisoformat(s).replace(tzinfo=TZ) if len(s)==16 else d.datetime.fromisoformat(s).astimezone(TZ)
def write(n,rows,fields):
 with (DATA/n).open('w') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
r=read('catches.csv'); fields=list(r[0]); key=os.getenv('OPENAI_API_KEY'); seen={x['photo'] for x in r}
for p in sorted((ROOT/'photos/inbox').rglob('*')):
 if p.suffix.lower() not in ('.jpg','.jpeg','.png','.webp'):continue
 h=hashlib.sha256(p.read_bytes()).hexdigest(); ident='P'+h[:16]
 if any(x['catch_id']==ident for x in r):continue
 if not key or '--offline' in __import__('sys').argv:continue
 angler=p.parent.name if p.parent.name in ('C','M') else ''
 mime={'.jpg':'jpeg','.jpeg':'jpeg','.png':'png','.webp':'webp'}[p.suffix.lower()]
 payload={'model':os.getenv('VISION_MODEL','gpt-4.1-mini'),'messages':[{'role':'user','content':[{'type':'text','text':'Extract original photo date and time (not phone clock), species DSM or Milkfish or Unknown. Return JSON keys timestamp_sgt (YYYY-MM-DD HH:MM or empty if any part uncertain), species, notes. Never guess year or location.'},{'type':'image_url','image_url':{'url':f'data:image/{mime};base64,'+base64.b64encode(p.read_bytes()).decode()}}]}],'response_format':{'type':'json_object'}}
 try:
  req=urllib.request.Request('https://api.openai.com/v1/chat/completions',json.dumps(payload).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json'}); a=json.load(urllib.request.urlopen(req,timeout=90)); v=json.loads(a['choices'][0]['message']['content']); r.append(dict(catch_id=ident,angler=angler,timestamp_sgt=v.get('timestamp_sgt') or '',species=v.get('species') or 'Unknown',location='Unknown',region='unknown',session_id='',photo=str(p.relative_to(ROOT/'photos/inbox')),status='review',notes=v.get('notes') or ''))
 except Exception as e: print('Photo failed:',p.name,type(e).__name__)
write('catches.csv',r,fields)
cache=DATA/'cache';cache.mkdir(exist_ok=True); now=d.datetime.now(TZ).date(); months={str(now)[:7],str(now+d.timedelta(days=35))[:7],str(now-d.timedelta(days=3))[:7]}
months|={x['timestamp_sgt'][:7] for x in r if len(x['timestamp_sgt'])>=16}; errors=[]
if '--offline' not in __import__('sys').argv:
 for m in sorted(months):
  p=cache/(m+'.json')
  if p.exists() and m<str(now)[:7]:continue
  try:
   url='https://vincentneo.github.io/SGTideTimings/archives/'+m+'.json'; a=json.load(urllib.request.urlopen(url,timeout=15)); assert isinstance(a,list) and a and all(x['classification'] in ('H','L') and math.isfinite(float(x['height'])) and dt(x['date']).strftime('%Y-%m')==m for x in a);p.write_text(json.dumps(a))
  except Exception as e:errors.append(m+': unavailable')
# Feed station is not independently verified; keep separate from user Tanjong Pagar series.
series={}
for p in cache.glob('*.json'):
 for x in json.loads(p.read_text()):series[dt(x['date']).isoformat()]=[float(x['height']),x['classification']]
manual={dt(x['timestamp_sgt']).isoformat():[float(x['height']),x['type']] for x in read('extrema.csv') if x['station']=='Tanjong Pagar'}
def feature(t,values):
 k=sorted(values);s=t.isoformat();i=bisect_right(k,s)
 if not 0<i<len(k):return None
 a,b=k[i-1:i+1];h0,c0=values[a];h1,c1=values[b];span=(dt(b)-dt(a)).total_seconds()/3600
 if not 2<=span<=9 or c0==c1:return None
 u=(t-dt(a)).total_seconds()/3600/span;h=h0+(h1-h0)*(1-math.cos(math.pi*u))/2;phase=('Flood' if c0=='L' else 'Ebb');stage=('Early ' if u<.5 else 'Late ')+phase.lower();return dict(height=round(h,2),stage=stage,range=round(abs(h1-h0),2),relative=round((h-min(h0,h1))/abs(h1-h0),3) if h1!=h0 else None,rate=round((h1-h0)*math.pi*math.sin(math.pi*u)/(2*span),3))
for x in r:
 try:t=dt(x['timestamp_sgt']);x['tide']=feature(t,manual);x['source']='Tanjong Pagar screenshot' if x['tide'] else ''; 
 except Exception:x['tide']=None;x['source']=''
 if not x['tide'] and x['region'] in ('core','western'):
  try:x['tide']=feature(t,series);x['source']='NEA archive (station unverified)' if x['tide'] else ''
  except Exception:pass
# hourly 2024 screenshot, independently transcribed
for x in r:
 if x['catch_id']=='M026':x['tide']=dict(height=1.37,stage='Ebb (mid)',range=None,relative=None,rate=-.5);x['source']='Tanjong Pagar hourly screenshot'
 if x['region'] not in ('core','western'):x['tide']=None;x['source']=''
# Publish only initials, not full names, photos or notes.
for x in r:
 if x['angler'] not in ('C','M'): x['angler']=''
 

public=[{k:v for k,v in x.items() if k not in ('photo','notes','session_id')}|{'session':hashlib.sha256((x['session_id'] or x['catch_id']).encode()).hexdigest()[:16]} for x in r]
(ROOT/'docs/data.json').write_text(json.dumps(dict(catches=public,extrema=series,manual=manual,ranges=read('daily_ranges.csv'),errors=errors,updated=d.datetime.now(TZ).isoformat())))
print('Built',len(r),'records;',len(series),'feed extrema')
