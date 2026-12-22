# 铨洲智造 · SOLIDWORKS 加工设计速查

[8 页速查手册](docs/铨洲智造_SOLIDWORKS加工设计速查.pdf) · [铨洲设计建议原件](references/quanzhou-12.18.pdf) · [下载 Codex 技能包](dist/solidworks-quanzhou-dfm.zip?raw=true)

按铨洲智造 2026 年 12 月 18 日第一版整理，覆盖金属铣件、碳纤维板和 303/304 不锈钢外圆。手册首页按特征跳转，末页是可打印的送样检查表。

## 查阅手册

| 速查页 | 用途 |
| --- | --- |
| 1–2 | 选料、加工范围、装夹与翻面 |
| 3–4 | 圆孔、沉孔、螺纹底孔和锁紧长度 |
| 5–6 | 清根避空、内槽、薄壁和碳板叠厚 |
| 7–8 | 外螺纹、退刀槽和 STEP 导出检查 |

原件第 1 页写孔深小于 5 倍径，第 8 页给出普通孔最大 8 倍径。对 5 至 8 倍径的孔，核实平台识别和钻削精度。最终以当前加工仿真和约定的验收要求为准。

## 使用 Codex 技能

解压技能包，将其中的 `solidworks-quanzhou-dfm` 文件夹放进 `~/.codex/skills/`。在新会话中输入以下请求。

> 使用 $solidworks-quanzhou-dfm 审查这个零件，列出超限特征、修改建议及铨洲原文页码。

[技能说明](SKILL.md) · [分类规则与页码](references/limits.md) · [尺寸检查脚本](scripts/check.py)

## 复算已量取的尺寸

以下两例分别检查直径 4 mm、深 24 mm 的圆孔，以及宽 2.5 mm、深 11 mm、使用 2 mm 铣刀的内槽。脚本仅计算输入的尺寸，不读取 CAD 文件。

```sh
python scripts/check.py hole 4 24
python scripts/check.py slot 2.5 11 --tool 2
```

## 重新编译手册

在 [TeX 源文件](docs/铨洲智造_SOLIDWORKS加工设计速查.tex) 所在目录用 XeLaTeX 连续编译两次，生成目录链接和书签。矢量图由 TikZ 绘制。
