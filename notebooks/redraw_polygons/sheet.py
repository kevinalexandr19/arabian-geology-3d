"""Contact sheets: satellite and relief with old (red) and new (cyan) outlines."""
from src import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from shapely import get_parts
COL=dict(zip(G.level1_class,G.level1_colour))
def lines(ax,g,**k):
    for p in get_parts(g):
        for r in (p.exterior,*p.interiors):x,y=r.xy;ax.plot(x,y,**k)
def sheet(ps,out,new=None,cols=3):
    n=len(ps);rows=math.ceil(n/cols);f,ax=plt.subplots(rows,cols*2,figsize=(cols*2*4,rows*4.15));ax=np.atleast_2d(ax)
    for a in ax.flat:a.axis('off')
    for i,p in enumerate(ps):
        z=np.load(f'{S}/sat/{p}.npz');b=z['b'];e=(b[0],b[2],b[1],b[3]);r,c=divmod(i,cols)
        d=z['dem'];km=(b[2]-b[0])*105/900
        hs=LightSource(315,45).hillshade(d,vert_exag=2,dx=km*1000,dy=km*1000)
        for j,im in enumerate((z['rgb'],None)):
            a=ax[r,c*2+j]
            if j==0:a.imshow(np.clip(im*1.15,0,255).astype(np.uint8),extent=e)
            else:
                a.imshow(hs,extent=e,cmap='gray',vmin=0,vmax=1)
                w=z['wc'];wat=np.where(w==80,1.,np.nan);a.imshow(wat,extent=e,cmap='Blues',vmin=0,vmax=1.6,alpha=.55)
                k=G.cx[b[0]:b[2],b[1]:b[3]]
                for q in k.itertuples():
                    lines(a,q.geometry,color=q.level1_colour,lw=1.6)
                    if q.pid!=p:
                        from shapely import box;pt=q.geometry.intersection(box(*b)).representative_point();a.text(pt.x,pt.y,q.pid[2:]+' '+q.GLG,fontsize=6,color='yellow',ha='center')
            lines(a,G.loc[p].geometry,color='red',lw=1.3)
            if new and p in new:lines(a,new[p],color='cyan',lw=1.3)
            a.set_xlim(e[0],e[1]);a.set_ylim(e[2],e[3])
            a.set_title(f'{p} {G.loc[p].GLG} {G.loc[p].level2_label or ""} {km*900:.0f} km',fontsize=9)
    plt.tight_layout(pad=.3);plt.savefig(out,dpi=68);plt.close()
if __name__=='__main__':
    off=[p for p in CH if G.loc[p].GLG in('Qf','Qsk','K','T','pC') and p not in('AG01838','AG01877','AG01889','AG04197')]
    rest=[p for p in CH if p not in off]
    import concurrent.futures as cf
    jobs=[(off[i:i+9],f'{S}/s{i//9}.png') for i in range(0,len(off),9)]+[(rest[i:i+9],f'{S}/r{i//9}.png') for i in range(0,len(rest),9)]
    with cf.ProcessPoolExecutor(4) as ex:list(ex.map(sheet,*zip(*jobs)))
    print(jobs)
