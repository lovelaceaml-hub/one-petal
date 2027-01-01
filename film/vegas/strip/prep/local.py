# everything from the map in metres round the church
import duckdb,numpy as np,pickle,time,sys; from common import *
import shapely
c=duckdb.connect(); c.execute('LOAD spatial'); t=time.time()
def loc(g): return shapely.transform(g,lambda p:np.c_[(p[:,0]-lo0)*kx,(p[:,1]-la0)*ky])
for k,q in dict(bld="select height,num_floors,class,name,has_parts,src",part="select height,min_height,num_floors,name,src",road="select subtype,class,subclass,name,road_flags",use="select class,subtype",infra="select class,subtype,height",water="select class,subtype").items():
    w=" where class in ('street_lamp','traffic_signals','parking','bridge','power_tower','mobile_phone_tower','fountain','parking_space','crossing','fence','wall','power_pole','utility_pole')" if k=='infra' else ''
    d=c.execute(f"{q},g from '{S}{k}.parquet'{w}").fetchnumpy(); g=loc(shapely.from_wkb(np.array([bytes(x) for x in d['g']],object)))
    o={a:np.ma.filled(v.astype(object),None) if hasattr(v,'mask') else v for a,v in d.items() if a!='g'}; o['g']=g; pickle.dump(o,open(S+k+'.pkl','wb')); print(k,len(g),time.time()-t,flush=True)
