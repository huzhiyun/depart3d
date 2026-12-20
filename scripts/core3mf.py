"""One or more closed meshes, 3MF core base materials. No slicer-specific profile."""
import re,zipfile,io
import xml.etree.ElementTree as ET
import numpy as np
from pipeline import require,assign,verify_export
NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
def export(m,key,mapping,target):
    colors=assign(m,key,mapping)
    buf=package([('part',m.vertices,m.faces,colors)])
    verify_export(m,key,mapping,*readback(buf))
    with open(target,'xb') as out:out.write(buf.getvalue())

def package(objects):
    """Each part is a separate build item in absolute bed coordinates."""
    palette=sorted({str(c) for _,_,_,colors in objects for c in colors})
    require(all(re.fullmatch('#[0-9A-F]{6}',s) for s in palette),'expected #RRGGBB')
    root=ET.Element('model',xmlns=NS,unit='millimeter',attrib={'xml:lang':'en-US'})
    sub=ET.SubElement
    r=sub(root,'resources')
    bases=sub(r,'basematerials',id='1')
    for i,color in enumerate(palette):sub(bases,'base',name='Material '+str(i+1),displaycolor=color)
    build=sub(root,'build')
    for index,(name,vertices,faces,colors) in enumerate(objects,2):
        mesh=sub(sub(r,'object',id=str(index),name=name,type='model',pid='1',pindex='0'),'mesh')
        vs=sub(mesh,'vertices')
        for xyz in vertices:sub(vs,'vertex',dict(zip('xyz',map(lambda v:repr(float(v)),xyz))))
        ts=sub(mesh,'triangles')
        for f,c in zip(faces,colors,strict=True):
            sub(ts,'triangle',dict(zip(('v1','v2','v3'),map(str,f))),pid='1',p1=str(palette.index(c)))
        sub(build,'item',objectid=str(index))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rel0" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',ET.tostring(root,encoding='utf-8',xml_declaration=True))
    buf.seek(0)
    return buf

def readback(file):
    with zipfile.ZipFile(file) as z:
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    def nodes(name):return root.findall('.//{'+NS+'}'+name)
    pal=[x.attrib['displaycolor'] for x in nodes('base')]
    require(len(nodes("mesh"))==1,"expected one mesh")
    v=np.array([[float(x.attrib[k]) for k in 'xyz'] for x in nodes('vertex')])
    t=nodes('triangle')
    f=np.array([[int(x.attrib[k]) for k in ('v1','v2','v3')] for x in t])
    return v,f,np.array([pal[int(x.attrib['p1'])] for x in t])
