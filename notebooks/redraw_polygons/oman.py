"""Sentinel-2 band-ratio images of the Jabal Akhdar and Saih Hatat domes, used to trace the contacts."""
from sheet import *
from scipy import ndimage as nd
import shapely,concurrent.futures as cf
W={'ja':(56.85,22.93,58.0,23.62),'sh':(58.12,22.95,59.0,23.72)}
def fetch(k):
    f=f'{S}/sat/o_{k}.npz'
    if os.path.exists(f):return
    b=W[k];nx=1500;bands=['B02','B04','B08','B11','B12']
    n=nx;out={q:np.zeros((n,n),np.uint16) for q in bands};ts=set()
    for x in np.linspace(b[0],b[2],7):
        for y in np.linspace(b[1],b[3],7):ts.add(M.toMGRS(y,x,MGRSPrecision=0))
    ts=sorted(ts);
    with ThreadPoolExecutor(5) as ex:
        for t in ts:
            for p in scene(t):
                print(k,t,p,flush=True)
                list(ex.map(lambda q:warp(B+p+q+'.tif',b,n,1,Resampling.average,out[q]),bands))
    np.savez_compressed(f,b=np.array(b),dem=dem(b,n),**out)
def show(k):
    z=np.load(f'{S}/sat/o_{k}.npz');b=z['b'];e=(b[0],b[2],b[1],b[3]);A={q:z[q].astype(float) for q in('B02','B04','B08','B11','B12')}
    ok=A['B12']>0;st=lambda v:np.clip((v-np.percentile(v[ok],2))/(np.percentile(v[ok],98)-np.percentile(v[ok],2)),0,1)
    r=lambda a,c:A[a]/np.maximum(A[c],1)
    im1=np.dstack([st(A['B12']),st(A['B08']),st(A['B02'])]);im2=np.dstack([st(r('B11','B12')),st(r('B04','B02')),st(r('B11','B08'))])
    dx=(b[2]-b[0])*102000/1500;hs=LightSource(315,45).hillshade(z['dem'],vert_exag=1.5,dx=dx,dy=dx)
    for i,im in enumerate((im1,im2,None)):
        fg,a=plt.subplots(figsize=(20,20*(b[3]-b[1])/(b[2]-b[0])*1.09))
        if im is None:a.imshow(z['dem'],extent=e,cmap='terrain',vmin=0,vmax=2600);a.imshow(hs,extent=e,cmap='gray',alpha=.45)
        else:a.imshow(im,extent=e)
        for q in G.cx[b[0]:b[2],b[1]:b[3]].itertuples():
            lines(a,q.geometry,color='k',lw=2.6);lines(a,q.geometry,color='w' if q.pid not in CH else 'yellow',lw=1.3);pt=q.geometry.intersection(shapely.box(*b)).representative_point();a.text(pt.x,pt.y,q.pid[2:]+' '+q.GLG,fontsize=11,color='w',bbox=dict(fc='k',alpha=.5,lw=0))
        a.set_xlim(e[0],e[1]);a.set_ylim(e[2],e[3]);a.set_aspect(1.09);a.grid(alpha=.3);plt.tight_layout();plt.savefig(f'{S}/o_{k}{i}.png',dpi=70);plt.close()
if __name__=='__main__':
    with cf.ProcessPoolExecutor(2) as ex:list(ex.map(fetch,W))
    with cf.ProcessPoolExecutor(2) as ex:list(ex.map(show,W))
