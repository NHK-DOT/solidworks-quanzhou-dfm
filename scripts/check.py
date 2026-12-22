"""铨洲 12.18 几何初筛，mm。仅核对传入值，不判定平台验收。"""
import argparse
from decimal import Decimal as N, InvalidOperation

# 公称、铣件底孔、车件外螺纹大径
DATA = {k: tuple(N(x) for x in row.split()) for k, row in {
    'M2':'2 1.6 1.9', 'M2.5':'2.5 2.05 2.4', 'M3':'3 2.5 2.9',
    'M4':'4 3.3 3.9', 'M5':'5 4.2 4.9', 'M6':'6 5 5.9',
    'M8':'8 6.8 7.9', 'M10':'10 8.5 9.9', 'M12':'12 10.2 11.8'
}.items()}
UNC = {'UNC1/4-20':N('5.105'), 'UNC3/8-16':N('7.937')}

def nonnegative(s):
    try:
        v = N(s)
        if v.is_finite() and v >= 0:
            return v
    except InvalidOperation:
        pass
    raise argparse.ArgumentTypeError("请输入非负有限尺寸")

def positive(s):
    v = nonnegative(s)
    if v <= 0:
        raise argparse.ArgumentTypeError("尺寸须大于零")
    return v

def options():
    p = argparse.ArgumentParser(description=__doc__)
    sp = p.add_subparsers(dest='kind', required=True)
    def cmd(name, helptext, args):
        sub = sp.add_parser(name, help=helptext, description=helptext)
        for key in args.split():
            sub.add_argument(key, type=positive)
        return sub
    cmd('hole', '普通圆孔，孔径、加工深度', 'diameter depth')
    t = cmd('tap', '内螺纹，规格、底孔直径、模型孔深。默认通孔', '')
    t.add_argument('thread', type=str.upper, choices=list(DATA)+list(UNC))
    for key in ['pilot','depth']:
        t.add_argument(key, type=positive)
    t.add_argument('--blind', action='store_true', help='盲孔')
    t.add_argument('--side',type=nonnegative,help='攻牙后最薄侧壁')
    t.add_argument('--bottom',type=nonnegative,help='孔底最薄余量')
    t.add_argument('--effective',type=nonnegative,help='所需有效牙长')
    s = cmd('slot','直内槽，最窄宽、深度','width depth')
    s.add_argument('--tool',type=positive,help='实际铣刀直径')
    c = cmd('carbon','碳板，长、宽、名义厚度','length width thickness')
    c.add_argument('--count',type=int,default=1,help='叠装层数')
    c.add_argument('--panel',action='store_true',help='有拼板连接筋')
    u = cmd('turn','303/304 外圆，最大直径、总长','diameter length')
    u.add_argument('--thread', type=str.upper, choices=list(DATA))
    for key in ['major','pitch','groove','chamfer']:
        u.add_argument('--'+key,type=nonnegative if key in ('groove','chamfer') else positive)
    a=p.parse_args()
    if a.kind=='carbon' and a.count<1:
        p.error('层数须为正整数')
    if a.kind=='turn' and a.major is not None and not a.thread:
        p.error('--major 须指定 --thread')
    if a.kind=='tap' and a.bottom is not None and not a.blind:
        p.error('孔底检查需指定 --blind')
    return a

def audit(a):
    if a.kind=='hole':
        d,h=a.diameter,a.depth
        yield f'孔深/孔径 = {h/d:.3f}，原 1、8 页'
        if d<N('1.2'): yield '限制：孔径小于 1.2'
        if h>8*d: yield '限制：超过 8 倍径'
        elif h>=5*d: yield '复核：首页 <5 倍径，详页 ≤8 倍径，核对钻削精度和仿真'
        elif h>=4*d: yield '提示：4 至 8 倍径采用钻削，复核精度'
        elif h>3*d: yield '提示：3 至 4 倍径之间未明确加工方法'
        else: yield '提示：3 倍径内可考虑铣削'
    elif a.kind=='tap':
        spec=a.thread
        b=UNC[spec] if spec in UNC else DATA[spec][1]
        yield f'{spec} 底孔 Ø{b}，模型 Ø{a.pilot}，原 1、8 页'
        if b!=a.pilot: yield '复核：与识别表底孔不符'
        if a.side is None: yield '缺项：未提供攻牙后侧壁'
        elif a.side<1: yield '风险：侧壁不足 1，可能破壁'
        if a.effective is not None and a.effective>a.depth:
            yield '几何冲突：要求的有效牙长超过模型孔深'
        if a.blind:
            floor=max(a.pilot/2,N(1))
            yield f'建议：按底孔直径保守筛查，底壁 ≥{floor}，再核实丝锥余量'
            if a.bottom is None: yield '缺项：未提供孔底壁厚'
            elif a.bottom<floor: yield '风险：底壁不足建议值'
        if spec in UNC:
            yield '复核：UNC 表只列底孔，另查有效牙长'
            return
        d=DATA[spec][0]
        yield f'有效牙长上限 {5*d}，建议锁紧 {d} 至 {2*d}，不得超过实际有效牙长'
        if a.effective is not None and a.effective>5*d: yield '限制：有效牙长超过 5 倍公称直径'
        if a.blind:
            yield f'复核：盲孔牙深偏差约 1D（{d}），模型孔深不能直接作有效牙长'
        else:
            low=d*N('0.6' if d>=3 else '0.8')
            yield f'通孔最小牙深 {low}'
            if a.depth<low or (a.effective is not None and a.effective<low):
                yield '限制：通孔深度或指定牙长低于最小值'
    elif a.kind=='slot':
        yield f'内槽宽 {a.width}，深 {a.depth}，原 8、9 页'
        if a.width<N('1.25'): yield '限制：内槽宽小于 1.25'
        if a.tool is None:
            yield '缺项：未知刀径，不用槽宽推算深度上限'
            return
        if a.tool<1 or a.tool>a.width: yield '限制：刀径小于 1 或大于槽宽'
        yield f'深度上限 {5*a.tool}，清根避空半径 >{a.tool/2}'
        if a.depth>5*a.tool: yield '限制：槽深超过 5 倍刀径'
    elif a.kind=='carbon':
        t=a.thickness
        yield f'碳板 {a.count} 层，原 14 页'
        if a.panel: yield '限制：碳板禁止拼板'
        if max(a.length,a.width)>300 or t>5: yield '限制：超过 300×300×5 窗口'
        if t not in (1,2,3,5):
            yield '建议：选标准板厚 1、2、3、5，非标板厚需复核'
        else:
            yield f'厚度最坏叠加 {(t-N("0.2"))*a.count} 至 {(t+N("0.2"))*a.count}，未计其他间隙'
    elif a.kind=='turn':
        d=a.diameter
        yield f'按 Ø{d} 计算，长度上限取 3D 与 50 的较小值 {min(3*d,50)}，原 15 页'
        if d>18 or a.length>50 or a.length>3*d: yield '限制：尺寸或长度比超限'
        if d>N('17.9'): yield '建议：外径不超过 17.9'
        if d==18 or a.length==50: yield '复核：正好达到窗口边界'
        if a.thread:
            m=DATA[a.thread][2]
            yield f'{a.thread} 外牙建模大径 Ø{m}'
            if a.major is None: yield '缺项：未提供外牙建模大径'
            elif a.major!=m: yield '复核：外牙大径与表不符'
            if m>d or (a.major is not None and a.major>d): yield '几何冲突：牙段大径超过零件最大直径'
        if a.thread or any(v is not None for v in (a.pitch,a.groove,a.chamfer)):
            if None in (a.pitch,a.groove,a.chamfer): yield '缺项：需以实际螺距核查退刀槽深、C 值'
            if a.pitch is not None:
                for name,v in [('退刀槽深',a.groove),('C 值',a.chamfer)]:
                    if v is not None and v<a.pitch: yield f'限制：{name}小于螺距 {a.pitch}'

if __name__=='__main__':
    print('\n'.join(audit(options())))
    print('仅核对以上项目，平台识别和仿真另查。')
