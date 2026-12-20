import numpy as np
from uv_probe import sample,spread
tex=np.full((100,100,3),[20,110,200],dtype='B')
uv=np.array([[[.1,.1],[.9,.1],[.1,.9]]])
c,d=sample(uv,tex)
assert max(spread(d)[0])<1e-9
tex[:,64:]=[230,100,10]
c,d=sample(uv,tex)
assert spread(c)[0][0]<.01 and spread(d)[0][0]>.3
try:sample(uv+1,tex)
except ValueError:pass
else:raise AssertionError
print('UV sampling PASS')
