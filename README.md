# 专利附图 Pro · Patent Drawings Pro

**从数百份专利附图的绘制与返工实践中提炼，经 6.3 Astra 辅助改进。**

改了主视图，怎么确认侧视图也对得上？上一版只让改图 3，怎样知道其他页有没有被动过？这套中文 Codex Skill 把这些反复遇到的问题写成了绘图步骤、复核清单和两个可以单独运行的检查脚本。

适用于外观设计、实用新型和发明专利附图。可从实物照片、技术交底书、已有图纸或 CAD 源文件开始。

## 从一个常见的返工问题开始

例如，给外壳右侧加一个按键，六视图的外框尺寸可能完全正确，按键却被画到了左侧。检查时要分两步。

1. **量外框。** 对照主、后、俯、仰视图的宽度，主、后、左、右视图的高度，以及侧视图与俯仰视图的深度。
2. **找同一个点。** 选按键中心，量到两条固定边的距离。换到反面时按观察方向换算，再对照立体图确认凸起和遮挡。

第一步可以交给脚本。第二步要回到模型或实物证据，才能发现左右镜像、漏画和错面。

## 能帮你检查什么

| 工作 | 核对方式 |
| --- | --- |
| [外观设计](skills/patent-drawings-pro/references/design.md) | 用同一套几何生成多视图，核对孔位、表面图案、比例和可见性 |
| [装配图、分解图和剖视图](skills/patent-drawings-pro/references/technical.md) | 沿装配路径反向复装，区分实体与空腔，逐段追踪引线落点 |
| [局部返工](skills/patent-drawings-pro/references/history.md) | 记录修改区和保留区，检查同一特征在其他视图中是否受影响 |
| [交付检查](skills/patent-drawings-pro/references/acceptance.md) | 读回最终文件，检查页数、图号、标记、分辨率及可编辑性 |

## 安装到 Codex

在 GitHub 点击 **Code → Download ZIP**，解压后把 [`skills/patent-drawings-pro`](skills/patent-drawings-pro) 整个文件夹复制到下面任一目录。直接收到压缩包也可按同样步骤操作。

| 使用范围 | 放置后的入口文件 |
| --- | --- |
| 当前项目 | `.agents/skills/patent-drawings-pro/SKILL.md` |
| Windows 当前用户 | `%USERPROFILE%\.agents\skills\patent-drawings-pro\SKILL.md` |
| macOS 或 Linux 当前用户 | `~/.agents/skills/patent-drawings-pro/SKILL.md` |

保留文件夹内的子目录。在 Codex 输入 `$patent-drawings-pro` 选择技能。若列表尚未更新，重启 Codex。参见 [Codex 技能说明](https://learn.chatgpt.com/docs/build-skills)。

## 复制一句试试

上传对应资料后，按任务选择一条。

**核对外观七视图**

> $patent-drawings-pro 请对照 STEP 和七视图 PDF，检查六面比例、侧键方位、开孔和遮挡。先给出有问题的图号、位置和判断依据，保留原图。

**按批注修改结构图**

> $patent-drawings-pro 只修改图 3 的剖面和引线。对照图 1 确认实体与空腔，检查全套同号部件。导出后与原 PDF 逐页比对，报告其他页有没有变化。

## 可选的自动检查

使用绘图流程无需先安装以下依赖。运行随附脚本时，在技能目录中执行对应命令。示例 PDF 的前六页依次为主、后、左、右、俯、仰视图。

```bash
python -m pip install Pillow pypdfium2==5.13.0
python scripts/check_pdf.py "七视图.pdf" --pages 7 --six 1 2 3 4 5 6
python scripts/check_images.py "单图.zip" --format PNG --count 7 --dpi 300 --uniform
```

详见[脚本参数和判读方法](skills/patent-drawings-pro/references/checks.md)。绘图与格式转换取决于本地可用工具和源资料。脚本只能提示需要复查的位置，提交前请人工核对图面及适用要求。

**关于实践来源**　数百份指作者积累的绘图与修改经验。仓库中的示例已概括处理，未收录原始项目图纸和聊天记录。反馈问题时请使用可公开的示意材料。
