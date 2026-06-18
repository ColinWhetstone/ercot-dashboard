import numpy as np, json, datetime, os
HERE=os.path.dirname(os.path.abspath(__file__))
np.random.seed(11)
H=8760; hours=np.arange(H); doy=hours/24.0; hod=hours%24; dow=(hours//24)%7
t_season=68-22*np.cos(2*np.pi*(doy-205)/365)
t_diurnal=8*np.sin(2*np.pi*(hod-15)/24)
temp=t_season+t_diurnal+np.random.normal(0,3.5,H)
mask=(doy>38)&(doy<44); temp[mask]-=33   # February cold snap
cooling=np.clip(temp-72,0,None)*1.40
heating=np.clip(55-temp,0,None)*0.60
wk=np.where(dow<5,2.0,0.0); diurnal=3.5*np.sin(2*np.pi*(hod-16)/24)
demand=36+cooling+heating+wk+diurnal+np.random.normal(0,1.1,H)
demand=np.clip(demand,32,None)
cap=83.0; util=np.clip(demand/cap,0,1.05)
price=18+(np.clip(util,0,1)**11)*95
tight=util>0.92
price=price+tight*np.random.gamma(1.6,260,H)*np.clip(util-0.92,0,None)*22
price=np.clip(price+np.random.normal(0,2.5,H),9,5000)
D=365; dem_d=demand[:D*24].reshape(D,24); prc_d=price[:D*24].reshape(D,24); tmp_d=temp[:D*24].reshape(D,24)
start=datetime.date(2025,1,1)
dates=[(start+datetime.timedelta(days=int(i))).isoformat() for i in range(D)]
daily=dict(date=dates,
 peakDemand=[round(float(x),1) for x in dem_d.max(1)],
 avgPrice=[round(float(x),1) for x in prc_d.mean(1)],
 maxPrice=[round(float(x),0) for x in prc_d.max(1)],
 avgTemp=[round(float(x),1) for x in tmp_d.mean(1)])
season=lambda m:"Winter" if m in(12,1,2) else "Spring" if m in(3,4,5) else "Summer" if m in(6,7,8) else "Fall"
seasons=[season(int(d[5:7])) for d in dates]
prof={s:[round(float(dem_d[[i for i,ss in enumerate(seasons) if ss==s],h].mean()),1) for h in range(24)] for s in ["Winter","Spring","Summer","Fall"]}
scatter=[{"t":daily["avgTemp"][i],"d":daily["peakDemand"][i],"s":seasons[i]} for i in range(D)]
ph=np.sort(price)[::-1]; N=240
dur=[{"pct":round(100*i/N,2),"price":round(float(ph[int(i/N*(H-1))]),0)} for i in range(N)]
kpi=dict(peak=round(float(demand.max()),1),avgPrice=round(float(price.mean()),1),
 maxPrice=round(float(price.max()),0),twh=round(float(demand.sum())/1000,1),
 hrsAbove1000=int((price>1000).sum()),avgDemand=round(float(demand.mean()),1))
json.dump(dict(daily=daily,profile=prof,scatter=scatter,duration=dur,kpi=kpi),open(os.path.join(HERE,"_data.json"),"w"))
print("kpi",kpi)
