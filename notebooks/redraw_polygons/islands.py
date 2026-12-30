"""Second batch of islands (2026-12-30): the island polygons that the owner's review of 2026-12-29 did not cover.

Run after assemble.py (which rewrites scripts/polygon_shapes.geojson): this script adds its outlines to that file.
Islands are the WorldCover land bodies picked by the seed points; reefs with no dry land are traced on the bright
shallow water in Sentinel-2. Each polygon keeps to itself, so no neighbour changes. Then run
scripts/02_geology.py --shapes-only.

No island or reef clearly matches the polygons in UNMATCHED; the owner had them removed (EXCLUDE in polygon_overrides.csv)."""
from build_tools import *

UNMATCHED = 'AG02339 AG02403 AG02865 AG02872 AG04760 AG05010 AG05439 AG05942'.split()
REGION = {  # name: window lon0, lat0, lon1, lat1
 'tiran':(34.65,27.90,35.30,28.10),'neom':(35.98,26.88,36.05,26.93),'wajh':(36.3,24.85,37.25,26.22),'qunfudhah':(40.65,19.25,41.0,19.75),
 'farasan':(41.5,16.38,42.52,17.13),'yemen':(42.33,15.44,42.68,15.68),'zuqar':(42.65,13.64,42.84,13.90),'perim':(43.37,12.62,43.46,12.69),
 'failaka':(48.24,29.38,48.42,29.49),'bahrain':(50.35,25.56,50.85,26.20),'uae':(52.25,24.18,53.46,24.56),'hallaniyat':(55.94,17.46,56.11,17.57)}
SEED = {
 'tiran':{'AG01375':[(34.6997,28.0311)],'AG01412':[(35.1937,27.9567)]},
 'neom':{'AG01730':[(36.0137,26.9026),(35.9997,26.9121)]},
 'wajh':{'AG01977':[(36.3739,26.1802)],'AG02121':[(36.5645,25.7255),(36.5455,25.7536),(36.5446,25.7989),(36.6033,25.8815),(36.6008,25.7019)],
  'AG02194':[(36.5052,25.6381),(36.5430,25.7010),(36.5228,25.6746)],'AG02188':[(36.6417,25.7210)],'AG02201':[(36.6793,25.6908)],
  'AG02207':[(36.7454,25.6777),(36.7661,25.6938),(36.7575,25.6902)],'AG02222':[(36.7613,25.6627)],'AG02247':[(36.8849,25.6106)],
  'AG02255':[(36.9201,25.5940)],'AG02266':[(36.8473,25.5529)],'AG02267':[(36.9137,25.5519),(36.9094,25.5777)],'AG02280':[(36.7728,25.5306)],
  'AG02288':[(36.9614,25.5035),(36.9832,25.4940)],'AG02289':[(36.8052,25.4913)],'AG02309':[(36.9880,25.4510),(37.0010,25.4690)],
  'AG02310':[(36.9564,25.4640)],'AG02416':[(37.1732,25.1946),(37.1696,25.2131)],'AG02509':[(37.0858,24.9669),(37.0510,24.9731)],'AG02535':[(37.1838,24.9410)]},
 'qunfudhah':{'AG04889':[(40.7571,19.6619),(40.7429,19.6713),(40.7486,19.6839),(40.7406,19.6401)],'AG04926':[(40.7465,19.5168),(40.7380,19.5396),(40.7573,19.5246)],
  'AG04945':[(40.8938,19.4965),(40.9060,19.4844)],'AG04957':[(40.9264,19.4548),(40.9157,19.4721)],
  'AG04956':[(40.8193,19.4556),(40.8302,19.4280),(40.8408,19.4160),(40.8491,19.4064)],'AG04995':[(40.8869,19.3288)],'AG05004':[(40.8925,19.2805),(40.9053,19.2775)]},
 'farasan':{'AG05746':[(41.9209,17.0832),(41.9317,17.0862),(41.9443,17.0679)],'AG05747':[(42.0667,17.1079)],
  'AG05764':[(41.9040,16.8546),(41.9108,16.9849),(41.8897,16.9854),(41.8969,16.9792)],'AG05771':[(41.6839,16.9267),(41.7176,16.9140)],
  'AG05779':[(41.5836,16.8550),(41.5999,16.8646)],'AG05783':[(41.9091,16.7376),(42.0127,16.7843)],'AG05784':[(42.4114,16.8843)],'AG05789':[(42.3188,16.8632)],
  'AG05796':[(42.4479,16.7885),(42.4560,16.7699),(42.4616,16.8090)],'AG05805':[(42.2145,16.7538),(42.1971,16.7265),(42.2049,16.7175),(42.1924,16.7279),(42.2035,16.7380),(42.2190,16.7301),(42.2309,16.7364)],
  'AG05823':[(41.8676,16.6546)],'AG05825':[(42.0112,16.6272),(41.9816,16.5942)],'AG05854':[(42.0461,16.5453)],'AG05874':[(42.2677,16.4228)]},
 'yemen':{'AG06018':[(42.6084,15.6364)],'AG06033':[(42.5505,15.5695)],'AG06040':[(42.3778,15.5018)],'AG06046':[(42.5221,15.4978),(42.5075,15.4883)]},
 'zuqar':{'AG06413':[(42.7891,13.8600),(42.8207,13.8741)],'AG06433':[(42.7303,13.7166),(42.7877,13.7865)]},
 'perim':{'AG06510':[(43.4277,12.6524),(43.4097,12.6428)]},
 'failaka':{'AG01075':[(48.3209,29.4334)]},
 'bahrain':{'AG02129':[(50.3986,26.1483)],'AG02318':[(50.7518,25.6546),(50.7751,25.6633)],'AG02358':[(50.8024,25.6447)],'AG02340':[(50.8110,25.6747)]},
 'uae':{'AG02804':[(52.3151,24.4801)],'AG02843':[(53.3810,24.3806),(53.3909,24.3820),(53.3734,24.3789)],'AG02863':[(53.0871,24.3265)],
  'AG02875':[(53.1997,24.2981)],'AG02870':[(53.2520,24.2879)],'AG02911':[(53.4046,24.2090),(53.3947,24.2395)]},
 'hallaniyat':{'AG05549':[(56.0154,17.5168)]}}
REEF = {  # window, brightness threshold (0-1 between the 5th and 99th percentile of green), farthest distance (deg) from the old outline
 'AG01988':((36.38,26.12,36.475,26.215),.45,.012),'AG01814':((36.0,26.58,36.14,26.66),.45,.03),
 'AG02401':((37.10,25.21,37.165,25.275),.55,.004),'AG02568':((37.15,24.85,37.20,24.90),.55,.004)}

def land(name):
    b=REGION[name];n=int(min(3600,max(b[2]-b[0],b[3]-b[1])/.00027))
    m=worldcover(b,n);m=(m!=80)&(m!=0)
    return [q for q in ras(m,b) if q.area>1e-6]
def reef(p):
    b,f,d=REEF[p];n=700;v=tci(b,n)[...,1].astype(float);assert (v>0).mean()>.99,p+' image has blanks'
    v=nd.gaussian_filter(v,2);lo,hi=np.percentile(v,[5,99]);m=clean(v>lo+f*(hi-lo),3)
    o=G.loc[p].geometry;c=[q for q in ras(m,b) if q.distance(o)<d and q.area>5e-6 and q.distance(MAIN)>.002]
    return fin(union_all(c),.0004)

if __name__=='__main__':
    with ThreadPoolExecutor(6) as ex:L=dict(zip(REGION,ex.map(land,REGION)))
    N,far={},0
    for r,ps in SEED.items():
        for p,s in ps.items():
            hit=[]
            for t in s:
                q=min(L[r],key=lambda q:q.distance(Point(t)));far=max(far,q.distance(Point(t)));hit.append(q)
            g=union_all(hit)
            if p=='AG02804':g=g.intersection(box(52.2,24.474,52.4,24.6))   # Dalma without its harbour mole
            N[p]=fin(g,.0006 if g.area>1e-3 else .0003,holes=1e-4)
    print('largest seed miss, deg:',round(far,5))
    for p in REEF:N[p]=reef(p)
    # published neighbours keep their ground; every new outline stays clear of them and of each other
    for p in N:
        rest=union_all([g for q,g in G.geometry.items() if q not in N and g.distance(N[p])<.01]+[N[q] for q in N if q<p and N[q].distance(N[p])<.01])
        if N[p].intersects(rest):
            a=N[p].area;N[p]=shapely.set_precision(N[p].difference(rest.buffer(.0002)),1e-4);print('  cut back',p,f'{1-N[p].area/a:.1%}')
        assert not N[p].is_empty and N[p].is_valid,p
    km=lambda g:gpd.GeoSeries([g],crs=4326).to_crs(6933).area.iloc[0]/1e6
    fc=json.loads(OUT.read_text())['features'];keep=[f for f in fc if f['properties']['pid'] not in N]
    for p in N:
        a,c=G.loc[p].geometry,N[p]
        print(p,G.loc[p].GLG,'reef' if p in REEF else 'island',f'{km(a):.2f} -> {km(c):.2f} km2')
        keep.append({'type':'Feature','properties':{'pid':p,'method':'reef' if p in REEF else 'island'},'geometry':shapely.geometry.mapping(shapely.normalize(c))})
    keep.sort(key=lambda f:f['properties']['pid'])
    OUT.write_text('{"type":"FeatureCollection","features":[\n'+',\n'.join(json.dumps(f,separators=(',',':')) for f in keep)+'\n]}\n')
    print(len(N),'outlines added,',len(keep),'in the file')
