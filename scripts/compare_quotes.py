"""检查单件质量范围，按同条件复报判断单价和机加工工时是否同时下降。"""

import argparse
from decimal import Decimal, DecimalException


def number(value):
    try:
        n = Decimal(value)
        if n.is_finite():
            return n
    except DecimalException:
        pass
    raise argparse.ArgumentTypeError("请输入有限数值")


def positive(value):
    n = number(value)
    if n <= 0:
        raise argparse.ArgumentTypeError("数据须大于零，缺失的报价或工时可填 -")
    return n


def optional(value):
    return None if value.strip() in ("", "-") else positive(value)


def report(args):
    base, candidate = args.mass
    margin = base * args.limit / 100
    low, high = base - margin, base + margin
    ok = low <= candidate <= high
    change = (candidate - base) * 100 / base
    yield f"质量 {base} → {candidate} g（{change:+.2f}%），允许 {low}–{high} g，{'符合' if ok else '超出'}质量范围。"
    if not args.same_conditions:
        yield "未确认同条件，跳过单价和工时比较。"
        return

    decreases = []
    for label, unit, pair in (("单价", "元/件", args.price), ("机加工工时", "分钟/件", args.minutes)):
        if not pair or None in pair:
            yield f"{label}数据不全。"
            continue
        old, new = pair
        decreases.append(new < old)
        change = (new - old) * 100 / old
        delta = "持平" if new == old else f"{change:+.2f}%"
        yield f"{label} {old} → {new} {unit}（{delta}）。"
    if False in decreases:
        yield "单价、工时未同时下降。"
    elif len(decreases) < 2:
        yield "数据不足，无法判定双降。"
    else:
        yield "单价和工时均下降。" + ("满足质量约束。" if ok else "质量越界，方案未达标。")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    pair = dict(nargs=2, metavar=("基准", "候选"))
    p.add_argument("--mass", required=True, type=positive, help="单件质量，g", **pair)
    p.add_argument("--limit", required=True, type=number, metavar="百分数",
                   help="允许质量相对基准上下浮动的百分数，含边界，±20%% 填 20")
    p.add_argument("--price", type=optional, help="含税单价，元/件，缺项填 -", **pair)
    p.add_argument("--minutes", type=optional, help="实际机加工工时，分钟/件，缺项填 -", **pair)
    p.add_argument("--same-conditions", action="store_true",
                   help="确认材料、件数、表面处理、精度、交期、报价入口和工时口径一致")
    args = p.parse_args(argv)
    if not 0 <= args.limit <= 100:
        p.error("--limit 应为 0 至 100 的百分数")
    try:
        print("\n".join(report(args)))
    except DecimalException:
        p.error("输入数值超出计算范围")


if __name__ == "__main__":
    main()
