# DePart3D · 多色 3D 打印部件分区与分色

DePart3D is a Codex Skill and Python toolkit for reviewing multicolor figurine meshes, preserving structural boundaries and remapping materials. Includes synthetic tests and a 3MF example.

给多色 3D 打印手办做分色复核。先确定每个区域属于哪个部件，再决定纹理、包边和装饰如何分配耗材。适合已有网格、原始面索引以及候选分区的工作流。

例如，外袖翻边可保留独立标签，同时继承外袖的湖蓝色。若内袖用深蓝色，调色时可以检查外袖保护区，发现包边误用了内袖颜色。确认结构后，还可以沿原始网格边有限移动分界交点，减少曲线的局部起伏。

当前版本聚焦拆件前的部件分区与分色复核。自动封口、榫卯生成与多盘摆放尚未集成。

## 快速体验

需要 Python 3.11 或更高版本。下列命令适用于 macOS 和 Linux，在仓库根目录执行。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run_tests.py
mkdir -p examples-output
python scripts/sample_test.py examples-output
```

示例生成两个三色圆柱，分别是直径 24 mm、高 30 mm 的原尺寸版本和 80% 缩小版。脚本会回读颜色与几何，目标文件已存在时会停止，避免覆盖。可使用空目录再次运行。

如需运行 Blender 遮挡测试，使用本机 Blender 可执行文件路径。

```bash
python scripts/run_tests.py --blender /Applications/Blender.app/Contents/MacOS/Blender
```

## 安装到 Codex

仓库根目录包含 [SKILL.md](SKILL.md)。首次安装可执行下面的命令，再按上面的步骤配置 Python 环境。若已安装同名技能，先检查现有版本。

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/huzhiyun/depart3d.git ~/.codex/skills/depart3d
cd ~/.codex/skills/depart3d
```

在新任务中可以使用以下提示。

> 使用 depart3d 复核我的手办分色。分别检查正面、背面和遮挡区，保留原始面号和颜色。先给出容易混色的区域和待确认项，确认部件归属后再分配最多四种耗材。

## 工具与边界

| 模块 | 用途 |
| --- | --- |
| [UV 采样](scripts/uv_probe.py) | 比较三角面内部 4 点和 21 点取样，定位需要检查的颜色变化 |
| [区域复核](scripts/region_review.py) | 记录区域归属、复核依据与待确认项 |
| [层级配色](scripts/hierarchy.py) | 默认继承父级耗材，检查跨区、显式例外和受保护区域 |
| [曲线调整](scripts/edge_curve.py) | 在端点固定的开放链上拟合受约束样条 |
| [分区与换色](scripts/workflow.py) | 检查、冻结并重新分配 NPZ 网格数据的材料 |
| [3MF 示例](scripts/sample_test.py) | 构建已知分界的解析样件并回读验证 |

这是实验性工具集。复杂模型仍需要语义标注和多视角复核。各模块需按项目组合，底层命令不会自动完成所有语义检查。四色限制针对单次材料映射，整盘用色和打印机配置需另外验证。

示例使用 3MF Core 基础材料，切片器可能忽略其颜色。仓库不包含私人模型、机型工程、自动拆件服务或切片器。实际打印前请检查壁厚、装配间隙、支撑、耗材分配和切片预览。
