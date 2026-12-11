"""Tanjong Pagar astronomical proxy. No network or annual tables needed.
TICON-4 (DGFI-TUM), CC BY 4.0, Hart-Davis, Dettmering, Seitz (2025),
https://doi.org/10.17882/109129. Published via OpenTideConstants station
OTC-94bf73d6, 1984-2020 fit. Selected constituents; minor terms omitted.
Datum offset fitted to official December 2026 predictions, not certified LAT.
"""
import datetime as d
import numpy as np
from pyTMD.constituents import arguments
TZ=d.timezone(d.timedelta(hours=8))
SOURCE='TICON-4 Tanjong Pagar proxy (approximate datum)'
# amplitude in metres; Greenwich phase lag in degrees
CONSTANTS={
 'm2':(.795212,91.8002),'s2':(.322598,138.184),
 'n2':(.15535,72.8572),'k2':(.0961466,137.314),
 'k1':(.303645,351.873),'o1':(.296315,306.94),
 'p1':(.0944851,345.528),'q1':(.0601256,275.289),
 '2n2':(.0215897,48.5806),'nu2':(.0326115,73.3395),
 'mu2':(.00471783,272.149),'j1':(.0129597,354.042),
 'oo1':(.00795899,74.1885),'rho1':(.0136257,284.009),
 'm4':(.0145189,196.441),'m6':(.00939106,140.222),
 'ms4':(.0186082,231.589),'mn4':(.0049285,193.512),
 'l2':(.0324492,109.901),'t2':(.01546,121.076),
 'sa':(.130303,278.006),'ssa':(.0271041,160.951),
 'mf':(.00556501,330.486),'mm':(.0106058,17.5693),
}
# NEA/MSS monthly table, December 11-12 2026, SGT.
CAL=[('2026-12-11 01:13',2.8,'H'),('2026-12-11 06:20',1.7,'L'),('2026-12-11 11:48',3.1,'H'),('2026-12-11 18:33',.5,'L'),('2026-12-12 01:46',2.8,'H'),('2026-12-12 06:50',1.7,'L'),('2026-12-12 12:22',3.1,'H'),('2026-12-12 19:07',.6,'L')]
CHECK=[('2021-08-29 03:02',2.6,'H'),('2021-08-29 09:05',1.2,'L'),('2021-08-29 14:59',2.7,'H'),('2021-08-29 21:37',1.0,'L')]
def local(s): return d.datetime.fromisoformat(s).replace(tzinfo=TZ)
def raw(times):
    mjd=np.array([t.timestamp()/86400+40587 for t in times])
    names=list(CONSTANTS); a,g=np.array(list(CONSTANTS.values())).T
    u,f,G=arguments(mjd,names,corrections='FES')
    result=np.sum(f*a*np.cos(np.deg2rad(G-g)+u),axis=1)
    if not np.all(np.isfinite(result)): raise ValueError('Nonfinite harmonic predictions')
    return result

def extrema(start,end,offset):
    # Five-minute samples with quadratic sub-sample refinement.
    n=int((end-start).total_seconds()/300)+1
    ts=[start+d.timedelta(minutes=5*i) for i in range(n)]
    y=np.concatenate([raw(ts[i:i+10000]) for i in range(0,n,10000)])+offset
    out={}
    for i in range(1,n-1):
        left,mid,right=y[i-1:i+2]
        typ='H' if mid>left and mid>=right else 'L' if mid<left and mid<=right else None
        if typ is None: continue
        den=left-2*mid+right
        q=float(.5*(left-right)/den) if den else 0
        t=ts[i]+d.timedelta(seconds=round(q*300))
        h=mid+.25*(right-left)*q
        out[t.isoformat()]=[round(float(h),3),typ]
    return out

def check(rows,offset):
    start=local(rows[0][0])-d.timedelta(hours=4); end=local(rows[-1][0])+d.timedelta(hours=4)
    e=extrema(start,end,offset); errors=[]
    for stamp,h,typ in rows:
        t=local(stamp)
        candidates=[(abs((d.datetime.fromisoformat(k)-t).total_seconds())/60,v[0]) for k,v in e.items() if v[1]==typ]
        minutes,estimate=min(candidates)
        errors.append((minutes,abs(estimate-h)))
    return {'time_mae_min':round(float(np.mean([x[0] for x in errors])),1),'height_mae_m':round(float(np.mean([x[1] for x in errors])),3),'max_time_min':round(max(x[0] for x in errors),1),'max_height_m':round(max(x[1] for x in errors),3)}

def generate(now,catch_dates):
    offset=float(np.mean([h for _,h,_ in CAL]-raw([local(s) for s,_,_ in CAL])))
    cal=check(CAL,offset); holdout=check(CHECK,offset)
    report={'source':SOURCE,'offset_m':round(offset,3),'calibration':cal,'holdout_2021':holdout}
    print('Harmonic validation:',report,flush=True)
    # Reject gross timing/datum errors; this is only a small pilot check.
    if any(x['max_time_min']>60 or x['max_height_m']>.45 for x in (cal,holdout)):
        raise ValueError('Harmonic pilot validation failed: '+str(report))
    start=min([now.replace(day=1),*catch_dates])-d.timedelta(days=2)
    end=d.date(now.year+2,1,3)
    return extrema(d.datetime.combine(start,d.time(),TZ),d.datetime.combine(end,d.time(),TZ),offset),report
