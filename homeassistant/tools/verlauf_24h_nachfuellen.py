# Fuellt die Display-Verlaufssensoren mit den letzten 24 h aus der HA-Datenbank
import sqlite3,json,os,time,urllib.request,math
T=os.environ['T']; API='http://127.0.0.1:8123/api/states/'
c=sqlite3.connect('file:'+os.path.expanduser('~/homeassistant/')+'config/home-assistant_v2.db?mode=ro',uri=True)
def rows(ent,since):
    q='''select s.last_updated_ts,s.state from states s join states_meta m on s.metadata_id=m.metadata_id
         where m.entity_id=? and s.last_updated_ts>=? order by s.last_updated_ts'''
    out=[]
    for ts,v in c.execute(q,(ent,since)):
        try: out.append((ts,float(v)))
        except: out.append((ts,None))
    return out
def series(ent,step,n,mode):
    end=math.floor(time.time()/step)*step; start=end-n*step
    r=rows(ent,start-86400); vals=[]; last=None; j=0
    for i in range(n):
        a=start+i*step; b=a+step
        while j<len(r) and r[j][0]<a: last=r[j][1]; j+=1
        inb=[]
        while j<len(r) and r[j][0]<b: inb.append(r[j][1]); last=r[j][1]; j+=1
        good=[x for x in inb if x is not None]
        if mode=='mean': v=(sum(good)/len(good)) if good else last
        else: v=last
        vals.append(v)
    return vals
def get(e):
    return json.load(urllib.request.urlopen(urllib.request.Request(API+e,headers={'Authorization':'Bearer '+T})))
def put(e,attrs):
    cur=get(e); a=dict(cur['attributes']); a.update(attrs)
    d=json.dumps({'state':time.strftime('%H:%M'),'attributes':a}).encode()
    urllib.request.urlopen(urllib.request.Request(API+e,data=d,method='POST',headers={'Authorization':'Bearer '+T,'Content-Type':'application/json'}))
fmt=lambda vals,f: ','.join('' if v is None else f(v) for v in vals)
netz=series('sensor.netzleistung_gesamt',600,144,'mean')
solar=series('sensor.balkonkraftwerk_leistung',600,144,'mean')
put('sensor.display_verlauf_netz',{'werte':fmt(netz,lambda v:str(round(v))),'solar':fmt(solar,lambda v:str(round(v)))})
print('netz',sum(v is not None for v in netz),'/144, min',min(v for v in netz if v is not None),'max',max(v for v in netz if v is not None))
for r in ['wohnzimmer','lukas_wohnzimmer','elternschlafzimmer','bad','aussen']:
    t=series('sensor.waermepumpe_aussentemperatur' if r=='aussen' else f'sensor.{r}_temperatur',900,96,'last'); h=series(f'sensor.{r}_luftfeuchtigkeit',900,96,'last')
    put(f'sensor.display_verlauf_{r}',{'t':fmt(t,lambda v:'%.1f'%v),'h':fmt(h,lambda v:str(round(v)))})
    print(r,'t',sum(v is not None for v in t),'h',sum(v is not None for v in h))
# Phasen (Detailseite "Phasen"): 10-Minuten-Mittel, 144 Werte
ph={p:series(f'sensor.strom_phase_{p}_leistung',600,144,'mean') for p in 'abc'}
put('sensor.display_verlauf_phasen',{p:fmt(v,lambda x:str(round(x))) for p,v in ph.items()})
print('phasen',{p:sum(x is not None for x in v) for p,v in ph.items()})

# Wärmepumpe: eigenes Skript waermepumpe_verlauf_nachfuellen.py
