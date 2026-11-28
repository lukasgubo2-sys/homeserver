# Füllt die Display-Verläufe der Wärmepumpe (sensor.display_verlauf_waermepumpe = 24 h in 10-min-Schritten,
# sensor.display_woche_waermepumpe = 7 Tage stündlich) aus der HA-Datenbank (Rohdaten, 10 Tage Aufbewahrung).
# Aufruf: T=$(cat ~/homeassistant/.ha-token) python3 tools/waermepumpe_verlauf_nachfuellen.py
# k = Anteil Kompressor an (%), p = mittlere Leistung (W), s = Kompressorstarts je Abschnitt, z_s = letzter Zählerstand
import sqlite3,json,os,time,urllib.request,math
T=os.environ['T']; API='http://127.0.0.1:8123/api/states/'
c=sqlite3.connect('file:'+os.path.expanduser('~/homeassistant/')+'config/home-assistant_v2.db?mode=ro',uri=True)
def roh(ent,since):
    q='''select s.last_updated_ts,s.state from states s join states_meta m on s.metadata_id=m.metadata_id
         where m.entity_id=? and s.last_updated_ts>=? order by s.last_updated_ts'''
    return list(c.execute(q,(ent,since)))
def zahl(s):
    try: return float(s)
    except: return None
def zeitgewichtet(ent,start,step,n,wert):
    """Zeitgewichtetes Mittel von wert(zustand) je Abschnitt; None, wenn weniger als 30 % des Abschnitts bekannt."""
    r=roh(ent,start-86400); out=[]
    for i in range(n):
        a=start+i*step; b=a+step; summe=0; bekannt=0; zust=None; t=a
        for ts,s in r:
            if ts<=a: zust=s; continue
            if ts>=b: break
            w=wert(zust)
            if w is not None: bekannt+=ts-t; summe+=w*(ts-t)
            zust=s; t=ts
        w=wert(zust)
        if w is not None: bekannt+=b-t; summe+=w*(b-t)
        out.append(summe/bekannt if bekannt>step*0.3 else None)
    return out
def starts(start,step,n):
    r=[(ts,int(v)) for ts,s in roh('sensor.waermepumpe_kompressor_starts',start-10*86400) if (v:=zahl(s)) is not None]
    def stand(t):
        v=None
        for ts,x in r:
            if ts>t: break
            v=x
        return v
    out=[]
    for i in range(n):
        a=stand(start+i*step); b=stand(start+(i+1)*step)
        out.append(b-a if a is not None and b is not None else None)
    return out, stand(start+n*step)
fmt=lambda vals: ','.join('' if v is None else str(round(v)) for v in vals)
def put(e,attrs):
    cur=json.load(urllib.request.urlopen(urllib.request.Request(API+e,headers={'Authorization':'Bearer '+T})))
    a=dict(cur['attributes']); a.update(attrs)
    urllib.request.urlopen(urllib.request.Request(API+e,data=json.dumps({'state':time.strftime('%H:%M'),'attributes':a}).encode(),method='POST',headers={'Authorization':'Bearer '+T,'Content-Type':'application/json'}))
for ent,step,n in (('sensor.display_verlauf_waermepumpe',600,144),('sensor.display_woche_waermepumpe',3600,168)):
    end=math.floor(time.time()/step)*step; start=end-n*step
    k=zeitgewichtet('binary_sensor.waermepumpe_kompressor',start,step,n,lambda s:{'on':100,'off':0}.get(s))
    p=zeitgewichtet('sensor.waermepumpe_wechselrichter_leistung',start,step,n,zahl)
    s,z=starts(start,step,n)
    put(ent,{'k':fmt(k),'p':fmt(p),'s':fmt(s),'z_s':'' if z is None else str(z)})
    print(ent,'Werte k/p/s:',sum(v is not None for v in k),sum(v is not None for v in p),sum(v is not None for v in s),'/',n,'Starts:',sum(v or 0 for v in s),'Zähler',z)
