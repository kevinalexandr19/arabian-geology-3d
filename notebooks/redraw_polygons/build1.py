"""New outlines, part 1: islands, reefs, hills and flats."""
from cand import *
from scipy import ndimage as nd
import pickle
from shapely import union_all,simplify,make_valid
from shapely.geometry import Point,Polygon
def ras(m,b):  # mask->geometry
    h,w=m.shape;m=m.astype(np.uint8)
    return [shape(g) for g,v in shapes(m,mask=m==1,transform=from_bounds(*b,w,h))]
def grid(p):
    z=np.load(f'{S}/sat/{p}.npz');b=z['b'];n=z['dem'].shape[0];lat=(b[1]+b[3])/2
    dy=(b[3]-b[1])/n*110600;dx=(b[2]-b[0])/n*111320*math.cos(math.radians(lat));return z,b,n,dx,dy
def slope(z,dx,dy,sm=100):
    d=nd.gaussian_filter(z['dem'].astype(float),(sm/dy/2,sm/dx/2));gy,gx=np.gradient(d,dy,dx);return np.degrees(np.arctan(np.hypot(gx,gy)))
def clean(m,r):  # close then open, radius px
    y,x=np.ogrid[-r:r+1,-r:r+1];k=x*x+y*y<=r*r;m=np.pad(m,r+1,mode='edge')
    m=nd.binary_opening(nd.binary_closing(m,k),k);return m[r+1:-r-1,r+1:-r-1]
def fin(g,tol=.0004,holes=0):
    ps=[]
    for q in shapely.get_parts(g):
        if q.geom_type!='Polygon':continue
        q=Polygon(q.exterior,[h for h in q.interiors if Polygon(h).area>holes] if holes else [])
        t=min(tol,math.sqrt(q.area)/12);q=simplify(q,t);ps.append(q)
    return shapely.set_precision(union_all(ps),1e-4)
N={}
# ---- islands: WorldCover land bodies picked by a point
SEED={'AG01365':[(34.7131,28.0470)],'AG01643':[(35.7658,27.1071)],'AG02259':[(36.8755,25.4042),(36.8405,25.4227),(36.9007,25.4285)],
'AG04942':[(40.7849,19.5062),(40.7972,19.4967),(40.8095,19.4858)],'AG05568':[(55.8562,17.4916)],'AG05728':[(42.2050,17.1776)],'AG05753':[(41.7539,17.0562)],
'AG05757':[(42.3034,17.0434)],'AG05768':[(42.4172,16.9921),(42.4139,16.9847)],'AG05770':[(41.8024,16.9690)],'AG05791':[(42.1794,16.8071),(42.1838,16.8053),(42.1996,16.7964),(42.1973,16.7919)],
'AG05797':[(41.7432,16.7958)],'AG05811':[(41.7743,16.7127)],'AG05830':[(41.9173,16.6230)],'AG05834':[(42.2657,16.5910),(42.2570,16.6146),(42.2575,16.6001),(42.2662,16.6179),(42.2719,16.6213)],
'AG05841':[(42.3572,16.5796),(42.3402,16.5982),(42.3294,16.5750),(42.3300,16.5712)],'AG06447':[(42.7349,13.6165),(42.7496,13.6494),(42.7474,13.6380)]}
for p,s in SEED.items():
    c,_=land(p);g=[min(c,key=lambda q:math.dist((q.centroid.x,q.centroid.y),t)) for t in s];N[p]=fin(union_all(g),.0003)
# ---- reefs: bright shallow water
def reef(p,thr,dist,minpx=40):
    z,b,n,dx,dy=grid(p);v=z['rgb'].astype(float)[...,1];v=nd.gaussian_filter(v,2)
    c=[q for q in ras(clean(v>thr,3),b) if q.distance(G.loc[p].geometry)<dist and q.area>minpx*(b[2]-b[0])**2/n/n]
    print(p,'green pct',np.percentile(v,[5,50,90,99]).round(),len(c));return fin(union_all(c),.0005) if c else None
for p,t,d in(('AG01489',60,.002),('AG01808',55,.012),('AG02277',110,.001),('AG04775',50,.004)):
    g=reef(p,t,d)
    if g is not None:N[p]=g
# ---- hills / flats
def terrain(p,kind,thr,buf,r,sm=100,extra=None,same=True):
    z,b,n,dx,dy=grid(p);s=slope(z,dx,dy,sm);lnd=z['wc']!=80
    m=((s>thr) if kind=='hill' else (s<thr))&lnd
    if extra is not None:m&=extra(z)
    m=clean(m,max(1,round(r/dx)));o=G.loc[p].geometry
    g=union_all(ras(m,b)).intersection(o.buffer(buf))
    if same:
        q=G[(G.GLG==o_glg(p))&(G.pid!=p)&G.intersects(g)];g=g.difference(union_all(q.geometry.values)) if len(q) else g
    ps=[x for x in shapely.get_parts(g) if x.geom_type=='Polygon' and x.intersects(o)];g=max(ps,key=lambda x:x.area) if ps else None
    return fin(g,.0008,holes=.0002)
def o_glg(p):return G.loc[p].GLG
for a in(('AG06149','hill',6,.02,250),('AG06315','hill',5,.03,350),('AG06424','hill',5,.018,250),('AG06546','hill',6,.015,250),
         ('AG05993','flat',5,.02,250),('AG01838','flat',4,.012,200),('AG01877','flat',4,.015,200),('AG01889','hill',7,.01,350)):
    N[a[0]]=terrain(*a,same=a[0] not in('AG01838','AG01877','AG01889'))
z,b,n,dx,dy=grid('AG03086');q=np.percentile(z['dem'][shapely.contains_xy(G.loc['AG03086'].geometry,*np.meshgrid(np.linspace(b[0],b[2],n),np.linspace(b[3],b[1],n)))],[2,10,50,90,98]);print('AG03086 floor',q)
m=clean(nd.gaussian_filter(z['dem'],3)<q[2]+4,8);N['AG03086']=fin(max([x for x in ras(m,b) if x.intersects(G.loc['AG03086'].geometry)],key=lambda x:x.area),.0008,.0002)
pickle.dump(N,open(S+'/N1.pkl','wb'))
for p in N:print(p,G.loc[p].geometry.area*1.18e4.__round__(0) if 0 else '',round(G.loc[p].geometry.area*12300*math.cos(math.radians(G.loc[p].geometry.centroid.y)),2),'->',round(N[p].area*12300*math.cos(math.radians(N[p].centroid.y)),3),N[p].geom_type,shapely.get_num_coordinates(N[p]))
