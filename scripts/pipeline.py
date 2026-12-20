"""Surface partition first. No material information is accepted by the cutter."""
from dataclasses import dataclass,replace
import hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

def require(ok,msg):
    if not ok: raise ValueError(msg)

def digest(*items):
    h=hashlib.sha256()
    for obj in items:
        a=np.ascontiguousarray(obj)
        h.update(str((a.dtype,a.shape)).encode()); h.update(a.tobytes())
    return h.hexdigest()

@dataclass(frozen=True)
class Proposal:
    vertices: np.ndarray
    faces: np.ndarray
    paths: tuple
    distance: np.ndarray
    pending: tuple=()
    source: str=''
    def key(self):
        return digest(self.source,self.vertices,self.faces,self.paths,self.distance,self.pending)

def suggest(vertices,faces,seeds,source='',review_band=0.0):
    """Seed vertices by semantic path. Only along mesh edges, never across empty space."""
    edges=np.unique(np.sort(np.stack((faces.ravel(),np.roll(faces,-1,1).ravel()),1),1),axis=0)
    L=np.linalg.norm(vertices[edges[:,0]]-vertices[edges[:,1]],axis=1)
    graph=coo_matrix((L,edges.T),shape=(len(vertices),)*2).tocsr()
    require(len(seeds)>=2 and all(len(ids)>0 for ids in seeds.values()),'missing seeds')
    d=np.stack([dijkstra(graph,directed=False,indices=ids,min_only=True) for ids in seeds.values()],1)
    require(np.isfinite(d).all(),'unreachable geometry: partition connected shells separately')
    pair=np.partition(d,1,axis=1)[:,:2]
    pending=tuple(np.flatnonzero(pair[:,1]-pair[:,0]<=review_band))
    return Proposal(vertices,faces,tuple(seeds),d,pending,source)

@dataclass(frozen=True)
class Partition:
    vertices: np.ndarray
    faces: np.ndarray
    parent: np.ndarray
    bary: np.ndarray
    region: np.ndarray
    paths: tuple
    definition: str
    def key(self):
        return digest(self.definition,self.paths,self.vertices,self.faces,self.parent,self.bary,self.region)

def clip(poly,field):
    # Exact half-space in the source triangle's barycentric coordinates
    out=[]
    for i,b in enumerate(poly):
        a=poly[i-1]; u=a@field; v=b@field
        if u*v<0: out.append(a+(b-a)*(u/(u-v)))
        if v<=0: out.append(b)
    return out

def build(p,approved):
    require(not p.pending,'unresolved regions')
    require(approved==p.key(),'boundary definition changed or not reviewed')
    V,F,D=p.vertices,p.faces,p.distance
    require(len(set(p.paths))==len(p.paths) and D.shape==(len(V),len(p.paths)) and np.isfinite(D).all(),'invalid fields')
    require(F.min()>=0 and F.max()<len(V) and np.isfinite(V).all(),'invalid input')
    tag=D.argmin(1)[F]
    same=(tag==tag[:,0,None]).all(1)
    shared={}; extra=[]; parents=[]; labels=[]; triangles=[]; weights=[]
    eye=np.eye(3)
    for i in np.flatnonzero(~same):
        face=F[i]; d=D[face]
        def point(w):
            active=np.flatnonzero(w>1e-12)
            if len(active)==1:return int(face[active[0]])
            # Identify by source edge and parameter, never by XYZ proximity.
            key=tuple(sorted((int(face[k]),round(float(w[k]),12)) for k in active))
            if key not in shared:
                shared[key]=len(V)+len(extra);extra.append(w@V[face])
            return shared[key]
        # Include regions crossing a face even if they contain none of its vertices.
        for j in range(D.shape[1]):
            poly=list(eye)
            for k in range(D.shape[1]):
                if k==j:continue
                poly=clip(poly,d[:,j]-d[:,k])
                if len(poly)<3:break
            for b in range(1,len(poly)-1):
                w=np.array([poly[0],poly[b],poly[b+1]])
                if abs(np.linalg.det(w))<1e-14:continue
                triangles.append([point(q) for q in w]);weights.append(w)
                parents.append(i);labels.append(j)
    plain=np.flatnonzero(same)
    mesh=Partition(np.vstack([V,np.asarray(extra).reshape(-1,3)]),
        np.vstack([F[plain],np.asarray(triangles,dtype=int).reshape(-1,3)]),
        np.concatenate([plain,np.asarray(parents,int)]),
        np.vstack([np.broadcast_to(eye,(len(plain),3,3)),np.asarray(weights).reshape(-1,3,3)]),
        np.concatenate([tag[plain,0],np.asarray(labels,int)]),p.paths,approved)
    audit(p,mesh)
    for a in (mesh.vertices,mesh.faces,mesh.parent,mesh.bary,mesh.region):a.setflags(write=False)
    return mesh

def audit(p,m):
    require(m.definition==p.key() and m.paths==p.paths,'stale definition')
    require(m.region.min()>=0 and m.region.max()<len(p.paths) and len(np.unique(m.region))==len(p.paths),'missing or unknown tag')
    require(m.parent.min()>=0 and m.parent.max()<len(p.faces),'invalid parent')
    require(m.faces.min()>=0 and m.faces.max()<len(m.vertices),'invalid index')
    total=np.zeros(len(p.faces))
    for start in range(0,len(m.faces),50000):
        s=slice(start,start+50000);w=m.bary[s];f=p.faces[m.parent[s]]
        require(w.min()>=-1e-10 and np.max(abs(w.sum(2)-1))<1e-10,'outside source')
        require(np.max(abs(w@p.vertices[f]-m.vertices[m.faces[s]]))<1e-8,'moved vertices')
        d=w@p.distance[f];own=np.take_along_axis(d,m.region[s,None,None],axis=2)[:,:,0]
        require(np.max(own-d.min(2))<1e-8,'cross-boundary face')
        require(np.all(d.mean(1).argmin(1)==m.region[s]),'invalid semantic ownership')
        area=np.linalg.det(w)
        require(area.min()>0,'flipped or collapsed triangle')
        np.add.at(total,m.parent[s],area)
    require(np.max(abs(total-1))<1e-9,'source coverage')
    f=m.faces.astype(np.int64);a=f.ravel();b=np.roll(f,-1,1).ravel()
    edges=np.sort(a*len(m.vertices)+b)
    require(np.all(np.diff(edges)>0) and np.array_equal(edges,np.sort(b*len(m.vertices)+a)),'open or nonmanifold edge')
    for pts in [m.vertices,m.vertices.astype('f')]:
        a,b,c=pts[f].transpose(1,0,2)
        require(np.all(np.any(np.cross(b-a,c-a)!=0,axis=1)),'degenerate output at export precision')

def assign(m,lock,mapping,limit=4):
    require(lock==m.key(),'partition modified')
    require(set(mapping)==set(m.paths),'palette coverage')
    require(all(isinstance(s,str) and s for s in mapping.values()) and len(set(mapping.values()))<=limit,'invalid palette')
    return np.array([mapping[k] for k in m.paths])[m.region]

def verify_export(m,lock,mapping,v,f,colors,limit=4):
    require(np.array_equal(m.faces,f) and m.vertices.shape==v.shape and np.max(abs(m.vertices-v))<1e-5,'geometry mismatch')
    require(np.array_equal(colors,assign(m,lock,mapping,limit=limit)),'paint mismatch')
