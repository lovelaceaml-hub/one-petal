"""Loads what the scene is built from into the work folder (ONE_PETAL_WORK, by default film/cosmos/build), 1.8 GB plus about 0.3 GB of map queries. Can be repeated: what is there is not loaded again.
Fixed files: downloads.csv next to this script, each with its address and sha256.
Queries: roads, buildings and land use from Overture Maps (one named release; Overture keeps a release online for a limited time only) and the bright minor planets from the JPL small body database (a living list, so a later copy can differ by a few bodies).
Air photographs and map tiles are loaded by fetch_ground.py, the laser survey by lidar.py, land height by relief.py and globe_height.py."""
import csv,hashlib,os,sys,time,urllib.request; from concurrent.futures import ThreadPoolExecutor
from geo import DL
UA={'User-Agent':'asset-fetch/1.0'}; REL='2026-12-16.0'
def digest(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while b:=f.read(1<<20): h.update(b)
    return h.hexdigest()
def load(u,p,want=None):
    if os.path.exists(p) and(want is None or digest(p)==want): return 0
    os.makedirs(os.path.dirname(p),exist_ok=True); q=p+'.part'
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=180) as r,open(q,'wb') as f:
                while b:=r.read(1<<20): f.write(b)
        except OSError as e:
            if k==4: sys.exit(f'This address does not answer: {u} ({e})')
            time.sleep(2**k); continue
        if want is None or digest(q)==want: n=os.path.getsize(q); os.replace(q,p); return n
    sys.exit('The file at this address is not the one the film was made with: '+u)
def maps():
    import duckdb; c=duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET memory_limit='3GB'; SET http_keep_alive=true; CREATE SECRET (TYPE s3, PROVIDER config, REGION 'us-west-2', KEY_ID '', SECRET '')")
    LV=(-115.50,35.86,-114.80,36.42); SW=(-126,26.5,-101.5,46.5); R=f's3://overturemaps-us-west-2/release/{REL}/'
    for theme,kind,cols,out,(w,s,e,n),more in(
        ('transportation','segment','id,subtype,class,subclass,ST_AsWKB(geometry) g,road_surface,road_flags,names.primary as name','lv_road',LV,''),
        ('buildings','building','height,num_floors,class,subtype,ST_AsWKB(geometry) g','lv_bld',LV,''),
        ('base','land_use','class,subtype,ST_AsWKB(geometry) g','lv_use',LV,''),
        ('base','infrastructure','class,subtype,height,ST_AsWKB(geometry) g','lv_infra',LV,''),
        ('transportation','segment','class,(bbox.xmin+bbox.xmax)/2 x,(bbox.ymin+bbox.ymax)/2 y,bbox.xmax-bbox.xmin dx,bbox.ymax-bbox.ymin dy','sw_roads_pts',SW,"AND subtype='road' AND class IN ('motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street','service')")):
        p=f'{DL}{out}.parquet'
        if os.path.exists(p): continue
        c.execute(f"COPY (SELECT {cols} FROM read_parquet('{R}theme={theme}/type={kind}/*',hive_partitioning=1) WHERE bbox.xmin<{e} AND bbox.xmax>{w} AND bbox.ymin<{n} AND bbox.ymax>{s} {more}) TO '{p}.part' (FORMAT PARQUET)"); os.replace(p+'.part',p); print(out,c.execute(f"select count(*) from '{p}'").fetchall()[0][0],'rows',flush=True)
if __name__=='__main__':
    rows=list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'downloads.csv'))))
    # Keep the addresses for the earlier studies. The current galaxy models
    # and dust shaders need no external pictures.
    rows = [r for r in rows if not r['file'].startswith('gal/')]
    with ThreadPoolExecutor(4) as ex: n=sum(ex.map(lambda r:load(r['download'],DL+r['file'],r['sha256']),rows))
    print(len(rows),'files ready, %.0f MB loaded'%(n/1e6),flush=True)
    load('https://ssd-api.jpl.nasa.gov/sbdb_query.api?fields=a,e,i,om,w,ma,epoch,H,class&sb-kind=a&sb-cdata=%7B%22AND%22%3A%5B%22H%7CLT%7C16.2%22%5D%7D',DL+'ast.json'); maps()
