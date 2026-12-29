"""Wider windows used for the coast shifts and AlUla."""
from sheet import *
def go(a):
    name,b,ps=a;f=f'{S}/sat/{name}.npz'
    if not os.path.exists(f):
        n=1100;np.savez_compressed(f,b=np.array(b),wc=worldcover(b,n),dem=dem(b,n),rgb=tci(b,n))
    z=np.load(f);b=z['b'];e=(b[0],b[2],b[1],b[3]);asp=1/math.cos(math.radians((b[1]+b[3])/2))
    fg,ax=plt.subplots(1,2,figsize=(20,10.5));dx=(b[2]-b[0])*105000/1100
    hs=LightSource(315,45).hillshade(z['dem'],vert_exag=2,dx=dx,dy=dx)
    ax[0].imshow(np.clip(z['rgb']*1.2,0,255).astype(np.uint8),extent=e);ax[1].imshow(hs,extent=e,cmap='gray');ax[1].imshow(np.where(z['wc']==80,1.,np.nan),extent=e,cmap='Blues',vmin=0,vmax=1.6,alpha=.5)
    for a in ax:
        for q in G.cx[b[0]:b[2],b[1]:b[3]].itertuples():
            lines(a,q.geometry,color='red' if q.pid in ps else q.level1_colour,lw=1.4)
            pt=q.geometry.intersection(shapely.box(*b)).representative_point();a.text(pt.x,pt.y,q.pid[2:]+' '+q.GLG,fontsize=8,color='yellow' if a is ax[1] else 'magenta',ha='center')
        a.set_xlim(e[0],e[1]);a.set_ylim(e[2],e[3]);a.set_aspect(asp);a.grid(alpha=.25)
    plt.tight_layout();plt.savefig(f'{S}/w_{name}.png',dpi=72);plt.close()
import shapely
if __name__=='__main__':
    J=[('neom',(35.5,26.9,36.0,27.35),['AG01643']),('wajh',(36.9,25.1,37.3,25.5),['AG02379']),('lith',(40.2,19.85,40.6,20.2),['AG04775']),('qunf',(40.6,19.3,41.0,19.7),['AG04942']),
     ('farn',(41.5,16.45,42.5,17.25),[p for p in CH if p[:4]=='AG05']),('dhof',(52.5,16.4,54.1,17.1),['AG05793','AG05820','AG05828','AG05801']),('shar',(55.8,17.7,56.5,18.1),['AG05440']),('ula',(37.75,26.45,38.02,26.75),['AG01838','AG01877','AG01889'])]
    import concurrent.futures as cf
    with cf.ProcessPoolExecutor(4) as ex:list(ex.map(go,J))
