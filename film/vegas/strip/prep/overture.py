# buildings, roads, water and lamps from Overture Maps, one kind for each call
import os; WORK=os.environ.get('ONE_PETAL_WORK','work')+'/'
import duckdb,sys,os
D=WORK
c=duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET memory_limit='2GB'; SET http_keep_alive=true; CREATE SECRET (TYPE s3, PROVIDER config, REGION 'us-west-2', KEY_ID '', SECRET '')")
LV=(-115.42,36.00,-114.98,36.33); w,s,e,n=LV; R='s3://overturemaps-us-west-2/release/2026-12-16.0/'
Q=dict(bld=('buildings','building','id,height,num_floors,class,subtype,roof_shape,has_parts,names.primary as name,sources[1].dataset src,ST_AsWKB(geometry) g'),part=('buildings','building_part','id,building_id,height,min_height,num_floors,roof_shape,names.primary as name,sources[1].dataset src,ST_AsWKB(geometry) g'),road=('transportation','segment','id,subtype,class,subclass,road_surface,road_flags,names.primary as name,ST_AsWKB(geometry) g'),use=('base','land_use','class,subtype,names.primary as name,ST_AsWKB(geometry) g'),infra=('base','infrastructure','class,subtype,height,ST_AsWKB(geometry) g'),water=('base','water','class,subtype,ST_AsWKB(geometry) g'))
k=sys.argv[1]; t,y,cols=Q[k]; p=D+k+'.parquet'
if not os.path.exists(p):
    c.execute(f"COPY (SELECT {cols} FROM read_parquet('{R}theme={t}/type={y}/*',hive_partitioning=1) WHERE bbox.xmin<{e} AND bbox.xmax>{w} AND bbox.ymin<{n} AND bbox.ymax>{s}) TO '{p}.part' (FORMAT PARQUET)"); os.replace(p+'.part',p)
print(k,c.execute(f"select count(*) from '{p}'").fetchall())
