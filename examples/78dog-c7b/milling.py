"""C-7b STEP pocket comparison. Run with cadquery-ocp and shapely. Units mm."""
from pathlib import Path
from math import pi, hypot, cos, sin
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_WIRE, TopAbs_REVERSED
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent
X, Y = -1.48288771292666, -76.98533232536569

def parts(s,kind):
    e=TopExp_Explorer(s,kind)
    while e.More():
        yield e.Current()
        e.Next()

def bounds(s):
    b=Bnd_Box()
    BRepBndLib.AddOptimal_s(s,b,False,False)
    return tuple(round(x,4) for x in b.Get())

def read(name):
    rd=STEPControl_Reader()
    assert rd.ReadFile(str(ROOT/name))==IFSelect_RetDone and rd.TransferRoots()
    s=rd.OneShape()
    assert BRepCheck_Analyzer(s).IsValid() and len(list(parts(s,TopAbs_SOLID)))==1
    return s

def outline(w):
    e=BRepTools_WireExplorer(TopoDS.Wire_s(w))
    coords=[]
    while e.More():
        edge=e.Current()
        c=BRepAdaptor_Curve(edge)
        a,b=c.FirstParameter(),c.LastParameter()
        if edge.Orientation()==TopAbs_REVERSED:
            a,b=b,a
        for k in range(181):
            p=c.Value(a+(b-a)*k/180)
            coords.append((p.X()-X,p.Y()-Y))
        e.Next()
    return Polygon(coords).buffer(0)

def inspect(s):
    pockets=[]
    surfaces=[]
    for f in parts(s,TopAbs_FACE):
        box=bounds(f)
        if box[2]==box[5]==30.5:
            wires=list(parts(f,TopAbs_WIRE))
            assert len(wires)==1
            pockets.append(outline(wires[0]))
        c=BRepAdaptor_Surface(TopoDS.Face_s(f))
        if c.GetType()==GeomAbs_Cylinder:
            cy=c.Cylinder()
            r=round(cy.Radius(),4)
            if r in (2.025,2.7,3,15,17.5,30,100):
                surfaces.append((r,box))
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(s,props)
    return sorted(pockets,key=lambda p:p.centroid.y),sorted(surfaces),props.Mass()

def offset_paths(p,d,step=.4):
    # Centre contours only, before leads, clearance moves, ramping and Z transitions.
    loops=[]
    k=0
    while True:
        q=p.buffer(-d*(.5+k*step),quad_segs=80)
        if q.is_empty:
            break
        for item in getattr(q,'geoms',[q]):
            loops.append(item.exterior)
        k+=1
    if not loops:
        return [],0,p.area
    swept=unary_union([line.buffer(d/2,quad_segs=80) for line in loops])
    return loops,sum(line.length for line in loops),p.difference(swept).area

def main():
    a,b=[read('C7b_'+k+'.step') for k in 'AB']
    assert bounds(a)==bounds(b)
    old,features,va=inspect(a)
    new,edited,vb=inspect(b)
    assert features==edited and len(old)==1 and len(new)==2 and vb<va
    assert abs((va-vb)-13*(sum(p.area for p in new)-old[0].area))<.35
    for label,group in [('A',old),('B',new)]:
        lands=[min(p.distance(Point(16.5*cos(i*pi/3),16.5*sin(i*pi/3))) for p in group)-2.025 for i in range(6)]
        print(label,'annulus mm', [round(x,3) for x in lands])
        assert min(lands)>2.999
    print('mass g',va*.00281,vb*.00281,'web mm',new[0].distance(new[1]))
    for step in (.35,.40,.45):
        for name,tools in [('A',[6]),('B',[6,6]),('B',[6,12])]:
            paths=[offset_paths(p,d,step) for p,d in zip(old if name=='A' else new,tools)]
            print(step,name,tools,'loops',sum(len(v[0]) for v in paths),'length',round(sum(v[1] for v in paths),2),
                  'uncovered mm^2',round(sum(v[2] for v in paths),4))

if __name__=='__main__':
    main()
