"""Mask-to-outline helpers for islands.py (same as in build1.py, which cannot be imported without running it)."""
from src import *
from scipy import ndimage as nd
import shapely
from rasterio.features import shapes
from shapely import union_all,simplify
from shapely.geometry import shape,box,Point,Polygon
BASE2='8a22c18'   # v1.2.0, the published geology these islands were checked on
G=gpd.read_file(io.BytesIO(subprocess.check_output(['git','show',BASE2+':docs/data/geology.geojson'],cwd=ROOT))).set_index('pid',drop=False)
_u=shapely.get_parts(shapely.coverage_union_all(G.geometry.values));MAIN=_u[shapely.area(_u).argmax()]
OUT=ROOT/'scripts/polygon_shapes.geojson'
def ras(m,b):
    h,w=m.shape;m=m.astype(np.uint8);return [shape(g) for g,v in shapes(m,mask=m==1,transform=from_bounds(*b,w,h))]
def clean(m,r):
    y,x=np.ogrid[-r:r+1,-r:r+1];k=x*x+y*y<=r*r;m=np.pad(m,r+1,mode='edge')
    m=nd.binary_opening(nd.binary_closing(m,k),k);return m[r+1:-r-1,r+1:-r-1]
def fin(g,tol=.0004,holes=0):
    ps=[]
    for q in shapely.get_parts(g):
        if q.geom_type!='Polygon':continue
        q=Polygon(q.exterior,[h for h in q.interiors if Polygon(h).area>holes] if holes else [])
        ps.append(simplify(q,min(tol,math.sqrt(q.area)/12)))
    return shapely.set_precision(union_all(ps),1e-4)
