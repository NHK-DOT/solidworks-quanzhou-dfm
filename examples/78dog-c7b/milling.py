"""C-7b STEP pocket comparison. Run with cadquery-ocp and shapely. Units mm."""
from pathlib import Path
from math import pi, ceil, cos, sin
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir, gp_Ax1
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

def pocket_floors(s):
    # The three blind holes also end at Z32. Keep the two large cavity floors only.
    rows=[]
    for f in parts(s,TopAbs_FACE):
        box=bounds(f)
        if box[2]!=box[5] or box[2] not in (30.5,31.5,32.0):
            continue
        props=GProp_GProps()
        BRepGProp.SurfaceProperties_s(f,props)
        if props.Mass()<100:
            continue
        wire,=parts(f,TopAbs_WIRE)
        w=BRepTools_WireExplorer(TopoDS.Wire_s(wire))
        edges=0
        while w.More():
            edges+=1
            w.Next()
        poly=outline(wire)
        assert abs(poly.area-props.Mass())<.1
        rows.append((poly,box[2]-17.5,edges,props.Mass()))
    return sorted(rows,key=lambda row:row[0].centroid.y)

def inspect(s):
    pockets=[row[0] for row in pocket_floors(s)]
    surfaces=[]
    for f in parts(s,TopAbs_FACE):
        box=bounds(f)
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

def section(s,y):
    plane=gp_Pln(gp_Pnt(X,Y+y,17.5),gp_Dir(0,1,0))
    face=BRepBuilderAPI_MakeFace(plane,-100.,100.,-100.,100.).Face()
    op=BRepAlgoAPI_Common(s,face)
    assert op.IsDone()
    g=GProp_GProps()
    BRepGProp.SurfaceProperties_s(op.Shape(),g)
    c=g.CentreOfMass()
    moments=[g.MomentOfInertia(gp_Ax1(c,axis)) for axis in (gp_Dir(0,0,1),gp_Dir(1,0,0))]
    return g.Mass(),*moments

def main():
    cases={'A':([13],[6]),'C':([13,14],[6,10]),'F':([14.5,14.5],[10,10])}
    original=read('C7b_A.step')
    _,features,va=inspect(original)
    blank=va+13*pocket_floors(original)[0][3]
    for label,(depth,tools) in cases.items():
        s=read('C7b_'+label+'.step')
        group,edited,v=inspect(s)
        assert bounds(s)==bounds(original) and features==edited
        floors=pocket_floors(s)
        assert [row[1] for row in floors]==depth and len(group)==len(tools)
        removal=sum(h*area for _,h,_,area in floors)
        assert abs(v+removal-blank)<.05
        print(label,'floor edges',sum(row[2] for row in floors),'removal mm^3',round(removal,2))
        if label=='F':
            assert .8<=v/va<=1.2
            blind_centres=[Point(15.8*cos(i*pi/6),15.8*sin(i*pi/6)) for i in (1,5,9)]
            margin=min(p.distance(q) for p in group for q in blind_centres)-2.7
            print('blind hole to pocket planar gap mm',round(margin,3))
            assert margin>1.24
        lands=[min(p.distance(Point(16.5*cos(i*pi/3),16.5*sin(i*pi/3))) for p in group)-2.025 for i in range(6)]
        assert min(lands)>2.999
        print(label,'mass g',round(v*.00281,3),'min land mm',round(min(lands),3))
        if len(group)>1:
            print('web mm',round(group[0].distance(group[1]),3))
        for y in (-17,14.289,23.25,25,30,35,41,43):
            print('y, area, Iz, Ix',y,*(round(value,2) for value in section(s,y)))
        for cutters in ([tools] if label=='A' else [[6,6],tools]):
            paths=[offset_paths(p,d,.4) for p,d in zip(group,cutters)]
            missing=sum(x[2] for x in paths)
            assert missing<.05
            print('tools',cutters,'one layer mm',round(sum(x[1] for x in paths),2),
                  'max 1 mm stepdown total mm',round(sum(x[1]*ceil(h) for x,h in zip(paths,depth)),2),
                  'uncovered mm^2',round(missing,4))

if __name__=='__main__':
    main()
