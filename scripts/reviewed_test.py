from reviewed import *
from region_review import ledger
from check import V,F
from copy import deepcopy
o=np.arange(4)
g=np.array([0,0,1,1])
s=digest(V,F)
obs=dict(key=digest(s,F,o,g),regions={str(i):dict(state='reviewed',path='test/'+str(i),views=['left','right'],reason='fixture',reviewer='test',independent_check=True) for i in range(2)})
book=ledger(F,o,g,s,obs)
# faces omit vertices 3,2,1,0 respectively
d=np.array([[0,1],[0,1],[1,0],[1,0]],float)
g=np.array([0,0,1,1])
assert not bind(V,F,o,g,book,s,d).pending
assert len(bind(V,F,o,g,book,s,d[:,::-1]).pending)==4
for change in ('mixed','source','order'):
    b=deepcopy(book)
    if change=='mixed':b['entries']['0']['state']='mixed'
    try:bind(V,F,o[::-1] if change=='order' else o,g,b,'x' if change=='source' else s,d)
    except ValueError:continue
    raise AssertionError(change)
print('review binding PASS')
