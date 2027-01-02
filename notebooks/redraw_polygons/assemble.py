"""Put the new outlines into the coverage; neighbours take or give ground; writes scripts/polygon_shapes.geojson."""
from src import G,S,CH,ROOT
import pickle,numpy as np,geopandas as gpd,shapely,json,warnings;warnings.filterwarnings('ignore')
from shapely import union_all,STRtree
N=pickle.load(open(S+'/N2.pkl','rb'));P=lambda g:[q for q in shapely.get_parts(g) if q.geom_type=='Polygon' and q.area>0]
km=lambda g:gpd.GeoSeries([g],crs=4326).to_crs(6933).area.iloc[0]/1e6
ISL=set('AG01365 AG01489 AG01643 AG01625 AG01808 AG02259 AG02277 AG04775 AG04942 AG05568 AG05728 AG05753 AG05757 AG05768 AG05770 AG05791 AG05797 AG05811 AG05830 AG05834 AG05841 AG06447 AG05793 AG05801 AG05820 AG05828 AG05440 AG05755 AG05072'.split())
import cand
_,_w=None,None;c,w=cand.land('AG06315');SEA=w.difference(union_all(c))
order=[p for p in N if p not in('AG05755','AG05072')]+['AG05755','AG05072']
for i,p in enumerate(order):N[p]=shapely.set_precision(N[p],1e-4)
allg=union_all([G.loc[p].geometry for p in N]+list(N.values()));T=G[G.intersects(allg)].pid.tolist()
out=G.geometry.to_dict();T=sorted(set(T)|set(N))
lines=shapely.set_precision(union_all([shapely.boundary(x) for x in list(N.values())+[G.loc[p].geometry for p in T]],grid_size=1e-4),1e-4)
faces=[f for f in shapely.get_parts(shapely.polygonize(P if False else list(shapely.get_parts(lines))))]
print(len(T),'touched',len(faces),'faces')
own=[None]*len(faces);rp=[f.representative_point() for f in faces];tT=STRtree([out[p] for p in T])
nT=STRtree([N[p] for p in order]);free=[];src={}
for i,r in enumerate(rp):
    h=nT.query(r,predicate='intersects')
    if len(h):own[i]=order[min(h)];continue
    q=[T[k] for k in tT.query(r,predicate='intersects')]
    if not q:continue
    if q[0] not in N:own[i]=q[0]
    elif q[0] in ISL or SEA.contains(r):own[i]=None
    else:free.append(i);src[i]=q[0]
bt=STRtree(faces)
def host(i,ban=()):
    best={}
    for k in bt.query(faces[i],predicate='intersects'):
        if k==i or not own[k] or own[k] in ban:continue
        l=shapely.intersection(shapely.boundary(faces[i]),shapely.boundary(faces[k])).length
        if l>0:best[own[k]]=best.get(own[k],0)+l
    return best
for i in list(free):   # AlUla: ground given up by the valley floor is Cambrian sandstone
    if src[i] in('AG01838','AG01877'):
        own[i]='AG01849' if src[i]=='AG01877' or rp[i].y<26.6665 else 'AG01811';free.remove(i)
while free:
    s=[(max(b.values()),i,max(b,key=b.get)) for i in free if (b:=host(i,ban=set()))]
    if not s:break
    l,i,p=max(s);
    b=host(i);nb={k:v for k,v in b.items() if k not in N};p=max(nb,key=nb.get) if nb else p
    own[i]=p;free.remove(i)
def rebuild(p):return union_all([faces[i] for i in range(len(faces)) if own[i]==p])
multi=set(p for p in N if len(P(N[p]))>1)
for rnd in range(3):
    ch=0
    for p in T:
        g=rebuild(p);ps=P(g)
        if len(ps)<2 or p in multi:continue
        big=max(ps,key=lambda q:q.area)
        for q in ps:
            if q is big:continue
            ids=[i for i in range(len(faces)) if own[i]==p and q.contains(rp[i])]
            b={};
            for i in ids:
                for k,v in host(i,ban={p}).items():b[k]=b.get(k,0)+v
            same={k:v for k,v in b.items() if G.loc[k].level1_class==G.loc[p].level1_class};b=same or {k:v for k,v in b.items() if k not in N} or b
            t=max(b,key=b.get) if b else None;print('  fragment of',p,G.loc[p].GLG,round(km(q),2),'km2 ->',t,G.loc[t].GLG if t else '')
            for i in ids:own[i]=t;ch=1
            if t is None:print('   dropped',q.wkt[:200])
    if not ch:break
R={p:rebuild(p) for p in T};ch=[p for p in T if not shapely.equals(R[p],out[p])]
new=out|{p:shapely.normalize(R[p]) for p in T}
arr=np.array([new[p] for p in G.pid],dtype=object)
# polygons outside T that share a new node get checked by the coverage test
print('valid',shapely.is_valid(arr).all(),'coverage',shapely.coverage_is_valid(arr),'empty',[p for p in T if R[p].is_empty])
print('changed',len(ch),'beyond review list:')
for p in ch:
    a,b=km(G.loc[p].geometry),km(R[p])
    if p not in N and abs(a-b)>.05:print('  ',p,G.loc[p].GLG,round(a,1),'->',round(b,1),len(P(R[p])))
pickle.dump({p:new[p] for p in ch},open(S+'/F.pkl','wb'));
print('total',round(sum(km(G.loc[p].geometry) for p in ch)),round(sum(km(R[p]) for p in ch)),'verts',sum(shapely.get_num_coordinates(G.loc[p].geometry) for p in ch),sum(shapely.get_num_coordinates(R[p]) for p in ch))
REEF={'AG01489','AG01808','AG02277','AG04775'};TRACED={'AG03076','AG03178','AG03203','AG03222'};COAST={'AG05793','AG05801','AG05820','AG05828','AG05440'}
TERRAIN={'AG06149','AG06315','AG06424','AG06546','AG05993','AG01838','AG01877','AG03086','AG04197'}
OWN={'AG01625':'island','AG05072':'coast','AG05755':'coast'}   # not on the review list, but their own shore was redrawn
def method(p):return OWN[p] if p in OWN else 'neighbour' if p not in CH else 'reef' if p in REEF else 'traced' if p in TRACED else 'coast' if p in COAST else 'terrain' if p in TERRAIN else 'island'
rec=[json.dumps({'type':'Feature','properties':{'pid':p,'method':method(p)},'geometry':shapely.geometry.mapping(shapely.set_precision(new[p],1e-4,mode='pointwise'))},separators=(',',':')) for p in sorted(ch)]
(ROOT/'scripts/polygon_shapes.geojson').write_text('{"type":"FeatureCollection","features":[\n'+',\n'.join(rec)+'\n]}\n')
