# 随附脚本使用指南

从含有 `SKILL.md` 的文件夹运行。建议使用独立的 Python 环境。图片检查需要 Pillow，PDF 检查另需 pypdfium2。下面的文件名、页数和 DPI 均为示例。

```bash
python -m pip install Pillow pypdfium2==5.13.0
python scripts/check_pdf.py --help
python scripts/check_images.py --help
```

## PDF 外框

```bash
python scripts/check_pdf.py "views.pdf" --pages 7 --six 1 2 3 4 5 6
```

`--six` 后按主、后、左、右、俯、仰的顺序列出实际页码，页码从 1 开始。若立体图排在首页，改成 `--six 2 3 4 5 6 7`。仅用同一比例、同一状态、每页一幅的正投影图。工具隐藏可提取文字，测量其余深色图形外框。页框、引线、阴影和转曲图名都可能放大测量结果。

每个轴打印四个尺寸与极差。默认超过 0.35 毫米会提示复查。用 `--tolerance-mm` 调整提示阈值。这个值只控制脚本输出。外框通过后仍需检查[孔位与可见性](design.md)。

## PDF 修订对照

```bash
python scripts/check_pdf.py "after.pdf" --before "before.pdf" --pages 3 --keep 1 3
```

两版页序应相同。逐页以 288 DPI 渲染，输出差异范围。列在 `--keep` 中的页面发生变化时会报错。差异框可能包含多处改动之间的未变图形。渲染相同的页面仍需单独验证文本、矢量及可编辑性。

对于带标号的结构图，可按需加 `--numbered` 检查每页能否提取独立数字，或加 `--paths` 检查每页有无矢量路径。数字转成轮廓后可能无法被提取。字框和周围线条过近时，按提示在成品中放大核对。

## 单图目录或 ZIP

```bash
python scripts/check_images.py "views.zip" --format PNG --count 7 --dpi 300 --uniform
python scripts/check_images.py "images" --format JPEG --count 6
python scripts/check_images.py "mono.zip" --format TIFF --count 3 --group4
```

`--format` 按扩展名选择一组，再核对文件实际编码。`--uniform` 检查像素画布是否一致。`--dpi` 同时核对两个方向的密度。`--group4` 检查单色 1 位 TIFF 的 Group 4 压缩。混合包按格式分别执行，核对跳过的文件。

脚本发现未满足的必需条件会返回非零状态。出现“复查”时请逐项判读，即便退出码为零。对称物体可能产生相同像素的图像，结合观察方向确认是否重复。
