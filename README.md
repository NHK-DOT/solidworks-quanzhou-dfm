# 铨洲智造 · SOLIDWORKS 加工设计速查

[8 页速查手册](docs/铨洲智造_SOLIDWORKS加工设计速查.pdf) · [铨洲设计建议原件](references/quanzhou-12.18.pdf) · [下载 Codex 技能包](dist/solidworks-quanzhou-dfm.zip?raw=true)

按铨洲智造 2026 年 12 月 18 日第一版整理，覆盖金属铣件、碳纤维板和 303/304 不锈钢外圆。手册首页按特征跳转，末页是可打印的送样检查表。

## 轻量化设计与复报

[力流、筋和减重窗口的选择](references/lightweight.md) · [工时与报价对比脚本](scripts/compare_quotes.py)

根据摸鱼斯基的[《轻量化设计指南》](https://zhuanlan.zhihu.com/p/466181447)整理。先沿载荷路径保留孔环、边框和支撑，再将剩余区域合并成可铣削的窗口。按[铨洲限制](references/limits.md)复核可加工性，分开评估质量、强度、工时和单价。

```text
使用 $solidworks-quanzhou-dfm，在当前 SOLIDWORKS 零件副本上简化铣削特征。
保持总长、配合面和安装孔不变。先画出力如何从夹持面传到孔组，保留筋根与孔环。
设计非圆形减重腔，避免狭窄通道，比较同一刀径和腔深能否加工。质量允许上下浮动 20%。
重开 STEP 查干涉和薄壁。按相同约束做仿真，分开报告改动区和总成的应力峰值。
没有同条件实际复报时，保留空白价格和工时，交付可单独询价的 STEP。
```

在技能目录运行下例。两列依次为基准和候选，缺失值填 `-`。核对材料、件数、表面处理、精度、交期和报价入口后才加 `--same-conditions`。

```sh
python scripts/compare_quotes.py --mass 146.32468 146.12411 --limit 20 --price 106.80 106.80 --minutes - - --same-conditions
```

## 实测样例 · 78DOG 小腿上管座的三轴铣削

[查看模型和强度对照](examples/78dog-c7b/) · [下载 F 版 STEP](examples/78dog-c7b/C7b_F.step?raw=true) · [同条件复报表](examples/78dog-c7b/quote.xlsx?raw=true)

原件 A 和保留纵筋的 C 同条件报价均为 106.80 元/件。F 改用圆角六边形腔与梯形腔，取消孔柱间的窄通道。两腔可以从同一面用 Ø10 铣刀加工，单件增重 18.62%，在本例允许的 ±20% 内。F 尚未复报。

![A 与 F 的分合面、质量和加工特征](examples/78dog-c7b/C7b_AF.png)

## 直接让 AI 改图

在 Windows 上打开要修改的 SOLIDWORKS 零件，让 Codex 连接本机 SOLIDWORKS。可以通过 COM 自动化或支持编辑的 SOLIDWORKS MCP 操作模型。这个技能提供铨洲的加工规则，实际改图需要可用的 CAD 编辑工具。

**改模型并同步工程图** · 复制这段到 Codex

```text
使用 $solidworks-quanzhou-dfm，按铨洲智造加工规范直接修改当前 SOLIDWORKS 零件。
先另存副本，保留原件。保持外形包络、安装孔位、配合面和关键公差不变。
检查内角避空、槽宽、孔深和螺纹底孔，直接修正不影响装配和强度的超限特征。
涉及承载、配合或设计意图不明确的地方，先列出来让我确认。
重建并复查模型。若有关联工程图，复制后重定向到新零件，核对尺寸和引线。
交付修改后的零件、STEP 和修改前后尺寸表。有关联工程图时一并导出 PDF。
```

**只审图，保留当前模型** · 截图中的用法

<img src="docs/codex-review.jpg" width="540" alt="在 Codex 中选择铨洲智造加工审查技能，检查当前 SOLIDWORKS 零件并给出修改尺寸">

```text
使用 $solidworks-quanzhou-dfm 检查当前 SOLIDWORKS 零件，按照铨洲智造加工规范审查，
指出不合规特征并给出修改尺寸。列出对应原文页码，不改动文件。
```

## 安装技能

1. 下载并解压 [技能包](dist/solidworks-quanzhou-dfm.zip?raw=true)，将其中的 `solidworks-quanzhou-dfm` 文件夹放进 `~/.codex/skills/`。
2. 在 Codex 新会话中输入 `$solidworks-quanzhou-dfm`，或选择“铨洲智造 · SOLIDWORKS 加工审查”。
3. 打开零件后，复制上面的改图或审图指令。只有截图时，可以先让 AI 标出疑点，尺寸需以模型或图纸标注为准。

[技能说明](SKILL.md) · [分类规则与页码](references/limits.md) · [尺寸检查脚本](scripts/check.py)

## 查阅手册

| 速查页 | 用途 |
| --- | --- |
| 1–2 | 选料、加工范围、装夹与翻面 |
| 3–4 | 圆孔、沉孔、螺纹底孔和锁紧长度 |
| 5–6 | 清根避空、内槽、薄壁和碳板叠厚 |
| 7–8 | 外螺纹、退刀槽和 STEP 导出检查 |

原件第 1 页写孔深小于 5 倍径，第 8 页给出普通孔最大 8 倍径。对 5 至 8 倍径的孔，核实平台识别和钻削精度。最终以当前加工仿真和约定的验收要求为准。

## 复算已量取的尺寸

以下两例分别检查直径 4 mm、深 24 mm 的圆孔，以及宽 2.5 mm、深 11 mm、使用 2 mm 铣刀的内槽。脚本仅计算输入的尺寸，不读取 CAD 文件。

```sh
python scripts/check.py hole 4 24
python scripts/check.py slot 2.5 11 --tool 2
```

## 重新编译手册

在 [TeX 源文件](docs/铨洲智造_SOLIDWORKS加工设计速查.tex) 所在目录用 XeLaTeX 连续编译两次，生成目录链接和书签。矢量图由 TikZ 绘制。
