"""Project-independent evidence ledger. An observation is not permission to manufacture."""
from pipeline import digest,require
import numpy as np

def ledger(faces,origin,regions,source,observations):
    require(len(faces)==len(origin)==len(regions),'region count')
    require(len(set(origin.tolist()))==len(origin) and np.min(origin)>=0,'source IDs')
    require(regions.dtype.kind=='i' and regions.min()>=-1,'region IDs')
    key=digest(source,faces,origin,regions)
    require(observations['key']==key,'stale atlas')
    entries={};paths={};records=observations['regions']
    for i in np.unique(regions):
        k=str(i)
        item=records.get(k,{'state':'unknown'})
        state=item['state']
        require(state in ('unknown','tentative','mixed','reviewed'),'invalid state')
        if state!='unknown':
            path=item['path']
            require(i>=0 and len(path.split('/'))>=2 and all(s.strip() for s in path.split('/')),'invalid path')
            require(len(set(item['views']))>=2 and item['reason'].strip(),'insufficient evidence')
            if state=='reviewed':require(item.get('independent_check') and item.get('reviewer'),'review required')
            paths.setdefault(path,[]).append(int(i))
        entries[k]=dict(item,faces=int((regions==i).sum()),source_set=digest(np.sort(origin[regions==i])))
    require(not set(records).difference(entries),'unknown region ID')
    pending=[int(k) for k,r in entries.items() if r['state']!='reviewed']
    return dict(key=key,source=source,entries=entries,paths=paths,pending=pending)

def semantic_ids(regions,book,faces,origin):
    require(book['key']==digest(book['source'],faces,origin,regions),'stale ledger')
    verified=ledger(faces,origin,regions,book['source'],dict(key=book['key'],regions=book['entries']))
    require(not verified['pending'],'unresolved evidence')
    paths=sorted(verified['paths'])
    return paths,np.array([paths.index(verified['entries'][str(i)]['path']) for i in regions],dtype=int)
