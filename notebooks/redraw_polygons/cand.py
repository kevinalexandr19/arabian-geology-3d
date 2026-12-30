"""Land bodies (WorldCover, not water) around each island polygon."""
from src import *
from rasterio.features import shapes
from shapely.geometry import shape,box
import shapely
def land(p,extra=()):
    z=np.load(f'{S}/sat/{p}.npz');b=z['b'];m=((z['wc']!=80)&(z['wc']!=0)).astype(np.uint8)
    return [shape(g) for g,v in shapes(m,mask=m==1,transform=from_bounds(*b,900,900))],box(*b)
if __name__=='__main__':
    ISL='AG01365 AG01489 AG01643 AG01808 AG02259 AG02277 AG02379 AG04775 AG04942 AG05568 AG05728 AG05753 AG05757 AG05768 AG05770 AG05791 AG05797 AG05811 AG05830 AG05834 AG05841 AG06447'.split()
    for p in ISL:
        o=G.loc[p].geometry;kx=111.3*math.cos(math.radians(o.centroid.y));c,w=land(p)
        a=lambda g:g.area*kx*110.6
        print(p,f'old {a(o):.2f} km2')
        for g in sorted(c,key=lambda g:-a(g))[:9]:
            if a(g)<.004:continue
            q=G[G.intersects(g)&(G.pid!=p)];d=g.centroid
            cov=', '.join(f'{r.pid} {r.geometry.intersection(g).area/g.area:.0%}' for r in q.itertuples())
            print(f'   {a(g):7.3f} at {d.x:.4f},{d.y:.4f} shift E{(d.x-o.centroid.x)*kx:+.1f} N{(d.y-o.centroid.y)*110.6:+.1f} gap {g.distance(o)*110:.1f}km edge={not w.contains_properly(g)} {cov}')
    print(G.geom_type.value_counts())
