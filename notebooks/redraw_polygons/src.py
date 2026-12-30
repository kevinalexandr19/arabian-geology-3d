"""Source data for redrawing the polygons of the 2026-12-29 review: WorldCover, Copernicus DEM, Sentinel-2.

Run order: src.py, wide.py, oman.py (downloads), build2.py (new shapes, imports build1.py), assemble.py (one gap-free
coverage), islands.py (the second batch of islands, 2026-12-30). The result is scripts/polygon_shapes.geojson. Working files go to data/interim/redraw/ (gitignored).
Extra packages for these scripts only: mgrs (Sentinel-2 tile names), scipy and matplotlib."""
import os,json,math,re,sys,time
os.environ['GDAL_DISABLE_READDIR_ON_OPEN']='EMPTY_DIR';os.environ['GDAL_HTTP_MAX_RETRY']='4'
import io,subprocess
from pathlib import Path
import pandas as pd
import numpy as np,rasterio,requests,geopandas as gpd,mgrs
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.transform import from_bounds
from rasterio.windows import from_bounds as wb
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[2]
BASE='0445a0c'   # the published geology the review was made on
S=str(ROOT/'data/interim/redraw');os.makedirs(S+'/sat',exist_ok=True)
CH=pd.read_csv(ROOT/'data/polygon_review_2026-12-29.csv').query("decision=='change'").pid.tolist()
G=gpd.read_file(io.BytesIO(subprocess.check_output(['git','show',BASE+':docs/data/geology.geojson'],cwd=ROOT))).set_index('pid',drop=False)
def window(b,pad=.6,mind=.09):
    x0,y0,x1,y1=b;w=max((x1-x0)*(1+pad),mind);h=max((y1-y0)*(1+pad),mind);s=max(w,h)
    cx,cy=(x0+x1)/2,(y0+y1)/2;return cx-s/2,cy-s/2,cx+s/2,cy+s/2
def warp(url,b,n,band=1,res=Resampling.nearest,out=None):
    with rasterio.open('/vsicurl/'+url) as d:
        bb=transform_bounds('EPSG:4326',d.crs,*b);bb=[max(bb[0],d.bounds[0]),max(bb[1],d.bounds[1]),min(bb[2],d.bounds[2]),min(bb[3],d.bounds[3])]
        if bb[0]>=bb[2] or bb[1]>=bb[3]:return
        w=wb(*bb,d.transform);sh=(max(1,min(int(w.height),n)),max(1,min(int(w.width),n)))
        a=d.read(band,window=w,out_shape=sh,resampling=res)
        t=from_bounds(*bb,sh[1],sh[0]);tmp=np.zeros((n,n),a.dtype)
        reproject(a,tmp,src_transform=t,src_crs=d.crs,dst_transform=from_bounds(*b,n,n),dst_crs='EPSG:4326',resampling=res)
        m=tmp!=0;out[m]=tmp[m]
def worldcover(b,n):
    o=np.zeros((n,n),np.uint8)
    for la in range(int(b[1]//3*3),int(b[3]//3*3)+1,3):
        for lo in range(int(b[0]//3*3),int(b[2]//3*3)+1,3):
            u=f'https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map.tif'
            try:warp(u,b,n,out=o)
            except rasterio.errors.RasterioIOError as e:print('wc',u[-20:],str(e)[:60])
    return o
def dem(b,n):
    o=np.zeros((n,n),np.float32)
    for la in range(math.floor(b[1]),math.floor(b[3])+1):
        for lo in range(math.floor(b[0]),math.floor(b[2])+1):
            k=f'Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM'
            try:warp(f'https://copernicus-dem-30m.s3.amazonaws.com/{k}/{k}.tif',b,n,res=Resampling.bilinear,out=o)
            except rasterio.errors.RasterioIOError:pass
    return o
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/';M=mgrs.MGRS();best={}
def scene(t):
    if t in best:return best[t]
    z,l,s=re.match(r'(\d+)(\w)(\w\w)',t).groups();c=[]
    def month(m):
        r=requests.get(B,params={'list-type':'2','prefix':f'sentinel-s2-l2a-cogs/{int(z)}/{l}/{s}/{m}/','delimiter':'/'},timeout=60).text
        return re.findall(r'<Prefix>([^<]+_L2A/)</Prefix>',r)
    def meta(p):
        n=p.split('/')[-2]
        try:j=requests.get(B+p+n+'.json',timeout=60).json()['properties'];return j.get('eo:cloud_cover',99)+j.get('s2:nodata_pixel_percentage',j.get('sentinel:data_coverage') and 100-j['sentinel:data_coverage'] or 0)*.5,p
        except Exception:return 999,p
    with ThreadPoolExecutor(8) as ex:
        ps=sum(ex.map(month,['2025/11','2025/12','2026/1','2026/2']),[])
        c=sorted(ex.map(meta,ps))
    best[t]=[p for v,p in c[:1] if v<60];return best[t]
def tci(b,n):
    o=np.zeros((n,n,3),np.uint8);ts=set()
    for x in np.linspace(b[0],b[2],4):
        for y in np.linspace(b[1],b[3],4):ts.add(M.toMGRS(y,x,MGRSPrecision=0))
    for t in ts:
        for p in scene(t):
            for k in range(3):
                try:warp(B+p+'TCI.tif',b,n,k+1,Resampling.average,o[...,k])
                except Exception as e:print('tci',t,str(e)[:80])
    return o
def get(p):
    f=f'{S}/sat/{p}.npz'
    if os.path.exists(f):return
    t=time.time();b=window(G.loc[p].geometry.bounds,mind=.12);n=900
    np.savez_compressed(f,b=b,wc=worldcover(b,n),dem=dem(b,n),rgb=tci(b,n));print(p,round(time.time()-t,1),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(8) as ex:
        for f in [ex.submit(get,p) for p in (sys.argv[1:] or CH)]:
            try:f.result()
            except Exception as e:print('ERR',repr(e)[:200])
