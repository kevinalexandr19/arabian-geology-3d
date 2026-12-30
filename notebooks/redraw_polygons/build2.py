"""New outlines, part 2: Yemen hills, AlUla, coast shifts (Dhofar, Sharbithat), Jeddah sabkha, Oman domes."""
from build1 import *
from shapely.geometry import LineString
P=lambda g:[q for q in shapely.get_parts(g) if q.geom_type=='Polygon']
SURF=G.level1_class.eq('Neogene-Quaternary surficial deposits')
def pick(p,m,buf,r,ov,clip=None,surf=False,hol=.0002,tol=.0007):
    z,b,n,dx,dy=grid(p);k=max(1,round(r/dx));m=clean(m&(z['wc']!=80),k);o=G.loc[p].geometry
    g=union_all(ras(m,b)).intersection(o.buffer(buf))
    if clip:g=g.intersection(box(*clip)).difference(union_all(G[(G.GLG==G.loc[p].GLG)&(G.pid!=p)&G.intersects(g)].geometry.values))
    if surf:g=g.difference(union_all(G[~SURF&(G.pid!=p)&G.intersects(g)].geometry.values))
    ps=[q for q in P(g) if q.intersection(o).area/q.area>ov and q.area>2e-5];return fin(union_all(ps),tol,hol)
def SL(p,sm=100):z,b,n,dx,dy=grid(p);return slope(z,dx,dy,sm),z,b,n
s,z,b,n=SL('AG06424');N['AG06424']=pick('AG06424',s>5,.012,120,.3,surf=True)
s,z,b,n=SL('AG06546');N['AG06546']=pick('AG06546',s>6,.012,200,.3,surf=True)
s,z,b,n=SL('AG06149');N['AG06149']=pick('AG06149',s>6,.03,200,.3,clip=(b[0],b[1]+.29*(b[3]-b[1]),b[0]+.655*(b[2]-b[0]),b[3]))
s,z,b,n=SL('AG05993');d=z['dem'];o=G.loc['AG05993'].geometry
X,Y=np.meshgrid(np.linspace(b[0],b[2],n),np.linspace(b[3],b[1],n));ins=shapely.contains_xy(o,X,Y);lo=np.percentile(d[ins],10);print('05993 floor',lo,np.percentile(d[ins],[50,90]))
N['AG05993']=pick('AG05993',(s<6)&(d<lo+45),.02,100,.15)
s,z,b,n=SL('AG01838');N['AG01838']=pick('AG01838',s<5,.008,100,.3)
# cape: old outline on land + the high ground to the SE
s,z,b,n=SL('AG06315');o=G.loc['AG06315'].geometry;L=union_all(ras(z['wc']!=80,b))
c=clean((nd.gaussian_filter(z['dem'],6)>35)&(X*0+1>0)&(z['wc']!=80),12)
f=lambda x0,y0,x1,y1:box(b[0]+x0*(b[2]-b[0]),b[3]-y1*(b[3]-b[1]),b[0]+x1*(b[2]-b[0]),b[3]-y0*(b[3]-b[1]))
cape=L.intersection(f(.47,.5,.70,.85)).intersection(union_all(ras(c,b)).buffer(.004).union(o))
N['AG06315']=fin(max(P(o.intersection(L).union(cape).buffer(.0015).buffer(-.0015)),key=lambda q:q.area).intersection(L),.0006,.0002)
N['AG06315']=max(P(N['AG06315']),key=lambda q:q.area)
del N['AG01889']
# one island, two source polygons: each keeps its side
i=N['AG01643'];a=G.loc['AG01625'].geometry;N['AG01625']=max(P(i.intersection(a)),key=lambda q:q.area);N['AG01643']=max(P(i.difference(a)),key=lambda q:q.area)
N['AG02259']=N['AG02259'].difference(G.loc['AG02345'].geometry)
# ---- coast moves
def coast(win,lo,hi,t,strips,out):
    z=np.load(f'{S}/sat/{win}.npz');b=z['b'];n=z['dem'].shape[0];lnd=(z['wc']!=80)&(z['wc']!=0)
    comp,_=nd.label(lnd);main=comp==np.bincount(comp[comp>0]).argmax()
    xs=b[0]+(np.arange(n)+.5)/n*(b[2]-b[0]);ys=b[3]-(np.arange(n)+.5)/n*(b[3]-b[1])
    real=np.array([ys[np.flatnonzero(main[:,k])[-1]] for k in range(n)])
    near=G[G.intersects(box(lo,b[1],hi,b[3]))];U=union_all(near.geometry.values)
    mp=np.array([shapely.intersection(U,LineString([(x,b[1]-.3),(x,b[3])])).bounds[1] for x in xs])
    w=np.clip(np.minimum((xs-lo)/t,(hi-xs)/t),0,1);off=real-mp;soff=nd.gaussian_filter1d(off,6)
    k=(xs>=lo)&(xs<=hi);print(win,'offset km',np.percentile(off[k&(w==1)]*110.6,[5,50,95]).round(1))
    new=mp+w*(real-mp);x=xs[k];sea=Polygon([(lo,b[1]-.3),(hi,b[1]-.3)]+list(zip(x[::-1],new[k][::-1])))
    cut=simplify(sea,.0008)
    def mv(g):return shapely.transform(shapely.segmentize(g,.004),lambda c:np.c_[c[:,0],c[:,1]+np.interp(c[:,0],xs,soff*w)])
    host0=max((q for q in near.itertuples() if q.pid not in strips),key=lambda q:q.geometry.intersection(cut).area)
    room=union_all([host0.geometry]+[G.loc[p].geometry for p in strips]).buffer(-.004)
    ns={p:mv(G.loc[p].geometry).intersection(room) for p in strips}
    whole=union_all([mv(G.loc[p].geometry).buffer(.0) for p in strips])
    touched=near[near.geometry.intersection(cut).area>1e-7]
    host=max((q for q in touched.itertuples() if q.pid not in strips),key=lambda q:q.geometry.intersection(cut).area).pid
    # everything south of the new coast becomes sea; strips take land, the host fills what they left on land
    for p in strips:
        g=ns[p].difference(cut)
        # let the strip reach the shore where only a sliver separates them
        out[p]=max(P(shapely.set_precision(simplify(g,.0006),1e-4)),key=lambda q:q.area)
    st=union_all([out[p] for p in strips]);old=union_all([G.loc[p].geometry for p in strips])
    for q in touched.itertuples():
        if q.pid in strips:continue
        g=q.geometry.union(old) if q.pid==host else q.geometry
        g=g.difference(cut).difference(st);out[q.pid]=max(P(shapely.set_precision(g,1e-4)),key=lambda z:z.area)
        print('  coast also moved for',q.pid,q.GLG,round((q.geometry.area-out[q.pid].area)*11800),'km2')
coast('dhof',52.77,53.99,.04,['AG05793','AG05801','AG05820','AG05828'],N)
coast('shar',55.86,56.36,.07,['AG05440'],N)
N['AG01838']=fin(union_all([Polygon(q.exterior) for q in P(N['AG01838'].buffer(.0025).buffer(-.004).buffer(.0015)) if q.area>1e-4]),.0008)
# sabkha north of Jeddah: closed low ground behind the coast road
z,b,n,dx,dy=grid('AG04197');X,Y=np.meshgrid(np.linspace(b[0],b[2],n),np.linspace(b[3],b[1],n))
road=np.interp(Y,[21.125,21.14,21.15,21.16,21.17,21.185],[39.189,39.1795,39.1745,39.172,39.1735,39.1755])
m=clean((nd.gaussian_filter(z['dem'],2)<2.3)&(X>road)&(Y>21.1265)&(Y<21.181),5)
N['AG04197']=fin(max([q for q in ras(m,b) if q.intersects(G.loc['AG04197'].geometry)],key=lambda q:q.area).buffer(.0015).buffer(-.003).buffer(.0015),.0006,1)
# ---- Oman, traced on Sentinel-2 band ratios (B11/B12, B04/B02, B11/B08) and relief
JK=Polygon([(57.085,23.36),(57.11,23.37),(57.14,23.372),(57.17,23.378),(57.21,23.37),(57.25,23.365),(57.30,23.355),(57.36,23.36),(57.40,23.362),(57.415,23.345),(57.45,23.34),(57.472,23.33),(57.49,23.30),(57.505,23.285),(57.53,23.28),(57.56,23.268),(57.59,23.285),(57.63,23.295),(57.66,23.295),(57.70,23.30),(57.73,23.31),(57.76,23.325),(57.80,23.33),(57.84,23.325),(57.86,23.30),(57.857,23.265),(57.835,23.24),(57.828,23.20),(57.812,23.17),(57.80,23.14),(57.79,23.115),(57.785,23.10),(57.765,23.085),(57.74,23.065),(57.715,23.04),(57.70,23.028),(57.685,23.012),(57.665,23.0),(57.65,23.01),(57.63,23.02),(57.605,23.035),(57.575,23.04),(57.555,23.045),(57.55,23.07),(57.562,23.09),(57.572,23.105),(57.565,23.132),(57.53,23.145),(57.49,23.138),(57.47,23.145),(57.44,23.155),(57.40,23.165),(57.37,23.18),(57.345,23.198),(57.31,23.205),(57.285,23.218),(57.265,23.24),(57.262,23.258),(57.25,23.272),(57.225,23.265),(57.215,23.28),(57.21,23.305),(57.185,23.31),(57.175,23.292),(57.16,23.292),(57.145,23.31),(57.135,23.33),(57.115,23.34),(57.09,23.335),(57.078,23.337)])
A=Polygon([(57.275,23.30),(57.29,23.318),(57.31,23.325),(57.355,23.325),(57.38,23.315),(57.40,23.31),(57.42,23.30),(57.445,23.29),(57.46,23.275),(57.468,23.25),(57.475,23.23),(57.50,23.235),(57.525,23.243),(57.545,23.237),(57.565,23.24),(57.585,23.233),(57.60,23.212),(57.63,23.203),(57.65,23.193),(57.655,23.183),(57.63,23.182),(57.60,23.185),(57.565,23.187),(57.545,23.195),(57.52,23.19),(57.49,23.183),(57.47,23.18),(57.44,23.182),(57.415,23.187),(57.385,23.203),(57.365,23.215),(57.345,23.222),(57.315,23.23),(57.298,23.24),(57.288,23.258),(57.28,23.28)])
Bw=Polygon([(57.69,23.27),(57.70,23.28),(57.73,23.275),(57.76,23.27),(57.785,23.26),(57.80,23.245),(57.808,23.225),(57.80,23.205),(57.788,23.18),(57.782,23.155),(57.77,23.142),(57.755,23.137),(57.742,23.143),(57.745,23.165),(57.74,23.19),(57.725,23.20),(57.70,23.21),(57.675,23.208),(57.665,23.22),(57.665,23.245),(57.675,23.26)])
tr=simplify(max(P(JK.buffer(-.009)),key=lambda q:q.area),.0012)
def chai(r):
    c=np.asarray(r.coords)[:-1]
    for _ in range(2):n=np.roll(c,-1,0);c=np.stack([.75*c+.25*n,.25*c+.75*n],1).reshape(-1,2)
    return c
sm=lambda g:shapely.set_precision(simplify(union_all([Polygon(chai(q.exterior)) for q in P(g)]),.0003),1e-4)
JK,tr=sm(JK),sm(tr);pz=sm(union_all([A,Bw])).intersection(tr.buffer(-.003))
N['AG03222']=pz;N['AG03203']=tr.difference(pz);N['AG03178']=JK.difference(tr)
SH=Polygon([(58.43,23.543),(58.465,23.553),(58.50,23.558),(58.53,23.55),(58.537,23.52),(58.545,23.50),(58.56,23.47),(58.62,23.468),(58.665,23.468),(58.705,23.46),(58.713,23.43),(58.72,23.40),(58.735,23.365),(58.735,23.33),(58.748,23.303),(58.775,23.275),(58.797,23.257),(58.802,23.23),(58.79,23.21),(58.765,23.205),(58.73,23.20),(58.70,23.205),(58.65,23.203),(58.63,23.196),(58.595,23.206),(58.575,23.22),(58.565,23.24),(58.555,23.262),(58.545,23.28),(58.50,23.29),(58.465,23.285),(58.468,23.25),(58.47,23.225),(58.44,23.215),(58.42,23.21),(58.395,23.22),(58.365,23.235),(58.345,23.26),(58.335,23.29),(58.325,23.32),(58.314,23.35),(58.316,23.385),(58.33,23.41),(58.355,23.415),(58.37,23.44),(58.38,23.47),(58.40,23.49),(58.41,23.515),(58.42,23.535)])
room=union_all([G.loc['AG03076'].geometry,G.loc['AG03057'].geometry]).buffer(-.008)
N['AG03076']=sm(max(P(sm(SH).intersection(room)),key=lambda q:q.area))
pickle.dump(N,open(S+'/N2.pkl','wb'))
for p in ['AG06424','AG06546','AG06149','AG05993','AG01838','AG06315','AG01643','AG01625','AG05793','AG05801','AG05820','AG05828','AG05440']:print(p,round(G.loc[p].geometry.area*11900,1),'->',round(N[p].area*11900,1),N[p].geom_type,shapely.get_num_coordinates(N[p]))
