# DePart3D · 多色 3D 打印拆件与摆盘

**把多色 3D 模型拆成适合你的打印机的零件，让每一盘用到的耗材都在上限内。** 适用于有多种材质或彩色贴图的模型，例如手办、玩具、道具和装饰件。

DePart3D is a Codex skill and Python toolkit for splitting multicolor 3D models into printable parts and grouping them on build plates under a per-plate filament limit.

给它模型、可用耗材数和打印空间。Skill 引导 Codex 识别部件、确定接缝、分色和检查装配。Python 工具负责在已确认的候选位置切开实体、封口、按颜色和尺寸摆盘，导出每盘的 3MF 和用色清单。

**整套可以有六色、十色，甚至更多。** 假设外壳用蓝、棕、金，护板用棕、金、黑，两件放一起只需要四种耗材。再放一个红色底座就要五种。每盘限四色时，底座应另开一盘，蓝色和红色都可以保留。

[安装](#安装) · [给 Codex 的提示词](#给-codex-的提示词) · [终端示例](#终端示例) · [参数](#命令行参数) · [分色原理](#如何让颜色贴合立体结构) · [开发与复核](SKILL.md)

## 安装

首次安装到 Codex，在 macOS 或 Linux 终端执行以下命令。需要 Python 3.11+。已有同名目录时先检查本地修改。

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/huzhiyun/depart3d.git ~/.codex/skills/depart3d
cd ~/.codex/skills/depart3d
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

在 Codex 新会话中用 `$depart3d` 调用。只用 Python 工具时可克隆到任意工作目录。下文命令均在仓库根目录、已激活虚拟环境时运行。

## 给 Codex 的提示词

### 从彩色模型开始

```text
$depart3d 把 ./model.glb 拆成适合多色 FDM 打印的零件。
打印机 Snapmaker U1，每盘最多 4 色，可用空间 270 × 270 × 270 mm。
成品高 200 mm，喷嘴 0.4 mm，层高 0.12 mm。零件间距 5 mm，距盘边 8 mm。
先用原色和几何结构判断部件归属，优先在自然接缝处分件。
同色组合优先放在一起，单件超色先尝试再拆，不能保色时列出并色方案等我确认。
给我拆件预览、接缝和装配说明、每盘用色表、每盘 3MF 和 plan.json。
```

### 限制可用耗材，保护关键细节

```text
$depart3d 检查 ./robot.glb。打印机有 4 个通道，支撑专用料占 1 个，
所以每盘模型最多 3 色。可轮换的模型耗材有蓝、白、黑、金、红。
面罩与外壳分开，金色徽标保色，外壳包边继承外壳色。
先给出每个零件的颜色和装配方向，再按相同用色优先摆盘。
```

### 换打印机或换配色

```text
$depart3d 沿用已复核的分区和原始标签，改成每盘 2 色，打印空间 180 × 180 × 180 mm。
重新检查单件用色、装配接缝和整盘用色。列出需要新增的切口，保留原版输出。
```

提示词中的尺寸、装配、保护区域和喷嘴层高由 Codex 在项目中处理。**复杂贴图需要先做语义分区**。单张贴图里画着皮带、金属扣和衣服时，不能直接把整张图指定成一种耗材。可以先让 Codex 做一个困难区域的多视角对照，再处理整件。

## 终端示例

### 用同一个六色实体试两种打印机

```bash
python scripts/split_print.py --demo --printer "Snapmaker U1" \
  --max-colors 4 --bed 270 270 270 --out examples-output/four
python scripts/split_print.py --demo --max-colors 2 \
  --bed 180 180 180 --out examples-output/two
```

样件为高 60 mm 的单一实体，沿高度每 10 mm 换一种颜色。五个交界面都允许切割。下表给出可复现的结果。

| 每盘上限 | 实际切口 Z（mm） | 拆件数 | 各盘用色数 |
| --- | --- | --- | --- |
| 2 色 | 20、40 | 3 | 2 / 2 / 2 |
| 4 色 | 40 | 2 | 4 / 2 |
| 6 色 | 无 | 1 | 6 |

### 用自己的 GLB

适合**每个具名材质只对应一种耗材**的静态模型。先把材质名映射到实际耗材色。将下面的键替换为 GLB 里的材质名，保存为 `materials.json`。

```json
{
  "Shell": "#079BD4",
  "Trim": "#079BD4",
  "Strap": "#BB7246",
  "Emblem": "#EFBA36"
}
```

```bash
python scripts/split_print.py --input robot.glb --materials materials.json \
  --max-colors 4 --bed 270 270 270 --margin 8 --gap 5 --out build/robot
```

每个网格节点应为一个闭合、方向一致的实体。程序应用场景变换，将 glTF 的米和 Y 向上转换为毫米和 Z 向上。映射会统一该材质下的全部三角面，**忽略该材质内的贴图细节**。顶点色、单材质多花纹、未封闭网格请先通过 Skill 处理。

### 用复核后的逐面分色数据

```bash
# 一个实体。只允许在这三个绝对 Z 高度选切口，单位 mm
python scripts/split_print.py --input painted.npz --candidates-z 25 50 80 \
  --max-colors 3 --bed 220 220 250 --out build/split

# 多个已拆好的零件。按用色与可用空间重新分盘
python scripts/split_print.py --input shell.npz badge.npz base.npz \
  --max-colors 4 --bed 270 270 270 --gap 6 --margin 8 --out build/plates
```

NPZ 由 [分色工作流](scripts/workflow.py) 的 `paint` 命令生成，也可以自行准备。每个文件包含毫米坐标 `vertices[N,3]`、从零开始的三角索引 `faces[M,3]`、每面一个大写十六进制耗材色 `colors[M]`。每个文件一个闭合实体，文件名须可区分。

## 命令行参数

| 参数 | 默认值 | 用法 |
| --- | --- | --- |
| `--input` 或 `--demo` | 必选其一 | 一个或多个 GLB / NPZ 文件，或内置六色样件 |
| `--materials` | GLB 必填 | 材质名到大写 `#RRGGBB` 的 JSON 映射 |
| `--printer` | `custom` | 写入清单的机型名。实际限制由下面两项指定 |
| `--max-colors N` | 4 | 每盘可用于模型的耗材数，正整数。预留支撑料时请扣除其通道 |
| `--bed X Y Z` | 270 270 270 | 打印空间，单位 mm。包含高度上限 |
| `--margin` / `--gap` | 5 / 5 | XY 盘边留白和零件包围盒间距，单位 mm |
| `--candidates-z Z ...` | 自有模型默认无 | 单实体允许切割的绝对高度，按需选用。不会强制切完所有位置 |
| `--out` | 必填 | 新目录，避免覆盖先前输出 |

每个色值代表一种耗材。相同色值会合计为一种，无法区分同色不同材质。脚本假定盘间可以换料。只装固定几卷料时，请把映射限制在这些料内。

**输出**包含 `plan.json` 和 `plate-01.3mf`、`plate-02.3mf` 等。清单列出机型、选中的切口、每盘用色、零件名、XY 包围盒左下角、尺寸及绕 Z 的旋转角。每盘一个通用 3MF Core 文件，每个零件为独立对象。切片软件可能忽略基础材料，打印前需核对实际耗材槽、支撑、擦料塔、装配公差和逐层预览。

## 如何让颜色贴合立体结构

以袖口为例。外袖翻边和深色内袖在投影中紧贴，直接沿画面色差描线容易把翻边涂成内袖色。DePart3D 先判断翻边属于哪一层，锁定归属后才调整线条。

1. **保留原色和原始面号。** [UV 面内采样](scripts/uv_probe.py) 对比每面 4 点与 21 点的颜色变化，标出可能跨色的三角形。原始贴图、面角 UV、结构标签、装饰标签和耗材映射分开保存。
2. **结合立体结构和可见性。** [多次网格分区的共识区域](scripts/consensus.py) 提供稳定的内部样本。[Blender 射线检查](scripts/seam_rays.py) 配合整件和隔离视角，分辨遮挡、折角、阴影及独立纹理。对证据冲突的区域保留未决状态。
3. **让色界穿过三角形。** [曲面分区](scripts/pipeline.py) 在原始三角面内按顶点代价插值，沿分界切成子面，记录父面和重心坐标。这样可以保留原表面，避免被原三角边的锯齿限制。
4. **先锁部件，再平滑。** [受约束样条](scripts/edge_curve.py) 固定端点，交点只能沿原网格边有限移动。[层级配色和保护区检查](scripts/hierarchy.py) 让包边默认继承外袖色，允许有依据的徽标单独用色。换耗材时可重用已冻结分区。
5. **最后执行实体切割和分盘。** [拆件工具](scripts/split_print.py) 从许可高度中优先选能容纳的最高下段，按原面编号传递外表面颜色。封口沿用该件外表面面积最大的耗材。摆盘检查颜色并集、间距和空间，优先复用已用耗材，允许平面旋转 90°。

前四步由 Skill 引导按模型执行。已完成分色的模型可以直接进入第五步。通用脚本使用水平切割和矩形包围盒贪心摆盘，不保证最少盘数。单件超色或超高且没有可行切口、底面放不下时会停止。复杂曲面拆件、榫卯和专用切片器多盘工程仍需在项目中单独设计。

## 验证与开发

```bash
python scripts/split_print.py --help
python scripts/run_tests.py
# 可选，加入 Blender 后台遮挡测试
python scripts/run_tests.py --blender /Applications/Blender.app/Contents/MacOS/Blender
```

[回归样例](scripts/split_print_test.py) 检查 1–6 色上限、切割前后体积与原色面积、同盘用色并集、空间超限、GLB 材质映射及导出 3MF 的对象与逐面颜色。合成测试不能替代实际模型的切片和试装。完整操作顺序和底层接口见 [SKILL.md](SKILL.md)。
