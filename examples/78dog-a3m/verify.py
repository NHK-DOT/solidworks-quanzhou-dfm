"""Geometry regression for 78DOG A-3m. Read-only, lengths in mm, mass in g."""
import argparse
import json
from collections import defaultdict
from math import pi
from pathlib import Path

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_WIRE, TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

HERE = Path(__file__).resolve().parent


def check(ok, message):
    if not ok:
        raise ValueError(message)


def parts(shape, kind):
    it = TopExp_Explorer(shape, kind)
    while it.More():
        yield it.Current()
        it.Next()


def load(path):
    rd = STEPControl_Reader()
    check(rd.ReadFile(str(path)) == IFSelect_RetDone and rd.TransferRoots(), path.name)
    s = rd.OneShape()
    solids = list(parts(s, TopAbs_SOLID))
    check(len(solids) == 1 and BRepCheck_Analyzer(s).IsValid(), 'Expected one valid solid')
    check(len(list(parts(s, TopAbs_FACE))) == len(list(parts(solids[0], TopAbs_FACE))),
          'Extra surfaces')
    return solids[0]


def bounds(s):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, box, False, False)
    return tuple(round(x, 4) for x in box.Get())


def measure(s, dim=3):
    props = GProp_GProps()
    fn = (None, BRepGProp.LinearProperties_s, BRepGProp.SurfaceProperties_s,
          BRepGProp.VolumeProperties_s)[dim]
    fn(s, props)
    return abs(props.Mass())


def diff(a, b):
    cut = BRepAlgoAPI_Cut(a, b)
    check(cut.IsDone() and BRepCheck_Analyzer(cut.Shape()).IsValid(), 'Boolean cut failed')
    return sum(measure(i) for i in parts(cut.Shape(), TopAbs_SOLID))


def holes(s):
    circles = defaultdict(float)
    for f in parts(s, TopAbs_FACE):
        surf = BRepAdaptor_Surface(TopoDS.Face_s(f))
        if surf.GetType() != GeomAbs_Cylinder:
            continue
        c = surf.Cylinder()
        r = round(c.Radius(), 4)
        if r not in (3, 57.5):
            continue
        axis = max(range(3), key=lambda i: abs(c.Axis().Direction().Coord()[i]))
        pos = tuple(round(x, 4) for i, x in enumerate(c.Location().Coord()) if i != axis)
        box = bounds(f)
        circles[axis,r,pos,box[axis],box[axis+3]] += surf.LastUParameter()-surf.FirstUParameter()
    out = sorted(k for k, ang in circles.items() if abs(ang-2*pi) < 1e-5)
    for axis, radius, n in [(1,57.5,2), (1,3,18), (0,3,4), (2,3,4)]:
        check(sum(k[:2] == (axis,radius) for k in out) == n, 'Hole count or direction changed')
    return out


def profile(s, y):
    faces = [f for f in parts(s, TopAbs_FACE)
             if bounds(f)[1] == bounds(f)[4] == y and bounds(f)[3]-bounds(f)[0] > 300]
    check(len(faces) == 1, 'Unexpected main face')
    other, windows = [], []
    for wire in parts(faces[0], TopAbs_WIRE):
        x, _, z, u, _, v = bounds(wire)
        if -25 < x < 20 and 30 < u < 73 and -57 < z < -40 and 40 < v < 57:
            windows.append(TopoDS.Wire_s(wire))
        else:
            other.append((bounds(wire), round(measure(wire,1), 4)))
    check(len(windows)==1 and len(other)==25, 'Expected one central window and 25 other loops')
    window = windows[0]
    face = BRepBuilderAPI_MakeFace(window, True).Face()
    return sorted(other), measure(window,1), measure(face,2), len(list(parts(window,TopAbs_EDGE)))


def verify(files):
    a = load(HERE/'A3m_A.step')
    base = [profile(a,y) for y in (5,18)]
    ah = holes(a)
    va = measure(a)
    for p in files:
        s = load(p)
        check(bounds(a)==bounds(s) and holes(s)==ah, 'Envelope or hole signature mismatch')
        for j,y in enumerate((5,18)):
            other, length, area, edges = profile(s,y)
            check(other == base[j][0], 'A non-window profile changed')
            check(abs((base[j][2]-area)*13 - (measure(s)-va)) < .001,
                  'Volume change not explained by window')
        if p.name != 'A3m_A.step' or p.resolve() != (HERE/'A3m_A.step').resolve():
            check(length < base[0][1]-.01, 'Window contour is not shorter')
            check(diff(a,s) < .001, 'Removed material outside original window')
        print(json.dumps(dict(file=p.name, profile_mm=round(length,3),
              profile_reduction_pct=max(0, round(100*(1-length/base[0][1]),2)),
              step_edges=edges, window_mm2=round(area,3),
              window_removal_cm3=round(area*.013,3), part_mm3=round(measure(s),3),
              added_g=round((measure(s)-va)*.00270,2),
              part_g=round(measure(s)*.00270,2))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidates', nargs='*', type=Path)
    args = parser.parse_args()
    try:
        verify(args.candidates or [HERE/f'A3m_{ch}.step' for ch in 'ABC'])
    except ValueError as e:
        parser.exit(1, f'FAIL | {e}\n')
