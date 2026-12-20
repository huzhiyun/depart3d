---
name: depart3d
description: 为多色 3D 打印拆件、分色和摆盘。用于将 GLB、带贴图模型或已分色网格按指定打印机的每盘颜色上限和打印空间拆成可装配零件，规划接缝、复核立体部件归属、按耗材组合分盘，并导出 3MF 和用色清单。适用于多色 FDM、模型切割、控制换料、换配色和重新排盘。
---

# DePart3D · 多色打印拆件

交付能装回原模型的零件和按打印机约束排列的打印盘。把每盘可用模型耗材数记为 K。每个零件和每一盘的耗材并集都必须不超过 K。不同盘可以换料时，整套模型可以超过 K 色。始终分开记录物理零件、结构语义、纹理细节、耗材和盘号。

## 从用户请求到打印盘

1. **提取约束。** 记录源文件、成品尺寸或比例、机型、可用打印空间、每盘耗材上限、可用色、专用支撑通道、间距、边距、装配方式和必须保色的部件。使用用户给的可用模型色数，避免重复扣减专用通道。只有机型名时核对实际配置。未知时可先给出有明确假设的计划。
2. **检查输入。** 读取节点、变换、材质、贴图、尺寸、闭合性、法线和连通体，保存原件及其摘要。将模型转换到目标毫米尺寸后再设计切口。保留原件到各零件的装配变换。GLB 每节点一实体、每材质一种已确认耗材时可直接使用下方 GLB 入口。有贴图细节、渐变、混色或顶点色时按后文语义流程处理，禁止按整张贴图指定耗材。
3. **确定部件和接缝。** 结合原色、几何折线、曲面连通和遮挡判断归属。优先利用已有零件、自然接缝、装饰边、背面接触区。不要切断连续外观面或产生需要单独粘贴的微小碎片。以困难区的同视角原色、分区和成品色对照验证方法。上下层归属优先于曲线平滑。
4. **决定实体拆分。** 先保色，按装配方向、单件用色、可打印方向、床面和高度选择切口。必要时在 Blender 或几何工具中为独立部件封口，设计定位销和插孔，检查插入路径、接触面积、壁厚和间隙。按用户要求处理支撑和比例版本。单件超过 K 色优先再拆，不可行时报告冲突区和拟合并的颜色，获得授权再并色。
5. **分盘。** 用下方脚本处理允许的水平切口或已分好的零件。优先让同耗材组合共盘，逐盘验证并集、盘边余量、零件间距和 Z 高度。专用支撑、擦料塔和裙边的可用空间要另行留出。超限需修正切口、朝向、分组或耗材方案。不要静默覆盖原有输出。
6. **交付。** 回读实际文件，比对面色、体积、尺寸、零件数和用色清单。给出模型预览、零件和装配对应表、每盘耗材列表、3MF 和检查结果。标明哪些经过几何验证、切片或实打。若用户要求专用多盘工程，须用对应格式另做并验证。通用输出每盘一个文件。

## 可执行入口

使用本技能目录内的 scripts 和安装了 requirements.txt 的 Python 3.11+。在仓库根目录执行，用户输入和输出建议用绝对路径。完整示例与参数见 [README](README.md)。

```bash
python scripts/split_print.py --demo --max-colors 4 --bed 270 270 270 --out demo-out
python scripts/split_print.py --input model.glb --materials materials.json --max-colors 4 --bed 270 270 270 --out model-out
python scripts/split_print.py --input painted.npz --candidates-z 25 50 80 --max-colors 3 --out split-out
python scripts/split_print.py --input a.npz b.npz --max-colors 2 --bed 180 180 180 --margin 8 --gap 5 --out plates-out
```

GLB 映射如 `{"Shell":"#079BD4","Badge":"#EFBA36"}`。具名材质下所有三角面会统一赋色。按 glTF 的米和 Y 轴向上读入，转为毫米和 Z 轴向上。NPZ 需使用毫米坐标，逐面保存大写 #RRGGBB。单个色值代表一种耗材。不要对同色不同材质共用一个色值。

仅在一个闭合实体上用 `--candidates-z` 提供许可的绝对切割高度。脚本按需从下到上贪心选择水平切口，封口颜色取该件原外表面面积最大的耗材。摆盘使用 XY 包围盒和 0° / 90° 方向。曲面接缝、榫卯、缩放和复杂方向优化需在输入阶段完成。输出 plan.json 和各盘 3MF Core 文件，不能据此推断切片器已经绑定耗材槽。

## 复杂贴图的结构分区和耗材映射

在 scripts 目录以装有 numpy、scipy、trimesh 的 Python 3.11+ 运行 python reviewed_test.py、python replay_test.py 和 python continuity_test.py。测试使用合成数据。不要以测试通过替代实际模型复核。

1. 保存原件摘要、变换、索引、UV 和原色。使用封闭定向网格。绑定时 source 应同时摘要原文件、顶点和变换。分别观察整体与去遮挡视图，注意前后景以及光照，保留不确定项。continuity.compare 只提议跨阴影保持同一材质，印花要独立判断。
2. 用 region_review.ledger 记录区域。origin 是唯一原始面号，regions 为有符号整数，负一表示未决。按部件/细节命名，原色另存。每个命名区至少两个不同观察角度和判断理由。混合区重新分区。只有独立复核后才填 reviewed，并记录 reviewer、independent_check。见 reviewed_test.py 的合成示例。
3. 对同一网格调用 reviewed.bind，按路径排序提供顶点数乘路径数的代价矩阵，最小值胜出。可由 pipeline.suggest 从核实的种子估算，传递所有 pending。面心与复核结论冲突或同分均须回查。面心相符不能证明整条边界正确，需另查轮廓、遮挡、细条和最小宽度。
4. 用 numpy.savez('proposal.npz', **vars(p)) 保存返回值。执行 python workflow.py inspect proposal.npz。复核后执行 python workflow.py freeze proposal.npz 已复核摘要 lock.npz，保留返回的分区摘要。指纹用于发现变化，不能证明人工批准。底层 CLI 可直接接收未绑定数据，生产流程必须先完成第 2、3 步。
5. 用 UTF-8 JSON 将每条路径映射到大写 #RRGGBB 耗材色，允许拆件前全模用色超过 K。执行 python workflow.py paint lock.npz 分区摘要 palette.json painted.npz。换色时沿用 lock。输出为网格中间件，继续执行 split_print.py 并检查装配公差和逐层切片。不要覆盖旧件。

## 锁定部件、调整曲线与继承颜色

在生产分区冻结前先锁定父级部件归属。用多视角检查外袖与内袖、背带与上衣、肩甲与袖身等相邻结构。在相同面索引上保存父级标签、独立子层标签、原始 UV 和原色。同一标签可被多个分离的子面继承。未决区域不得自动获得耗材色。

对已经确认的结构边界，可先在可回退副本上调用 `edge_curve.smooth_curve(vertices, chain, edge_endpoints, amount=.095, max_shift=.13)`。使用毫米坐标，vertices 是 float64 XYZ 数组，chain 是有序不重复的开放链顶点编号，edge_endpoints 形状为顶点数乘 2，每个内部交点对应其所在原网格边的两端编号。闭环或岔口先拆成端点固定的开链。程序原位移动已有交点，固定两端，只在原始边上有界滑动。默认位移上限 0.13 mm 供试验，需按实际模型调整。禁止直接改写已冻结分区。修改几何后重算父面重心坐标和摘要，回查父面覆盖、法线方向、零面积、薄壁和装配干涉，再冻结新分区。单次样条测试不承担这些检查。

调用 `hierarchy.materialize(structure, detail, rules, colors)` 为同索引子面生成耗材字符串。structure 和 detail 是一维整型数组，负一表示未决父级或没有子层。rules 用子层编号索引，colors 用父级编号索引。默认 limit=4。处理拆件前的完整模型时，显式将 limit 设为所有候选耗材数，含独立细节。拆件后用 split_print.py 按实际 K 验证每盘。示例中外袖包边保留独立编号 8，并继承外袖颜色。

```python
from hierarchy import materialize, assert_protected
import numpy as np
part = np.array([0, 0, 1])
leaf = np.array([-1, 8, -1])
rules = {8: {"belongs_to": 0}}
palette = ["#0999DA", "#162B48"]
result = materialize(part, leaf, rules, palette)
assert_protected(np.array(palette)[part], result, part == 0)
```

仅对有独立依据的子层指定 separate_pigment 和布尔值 approved=True。显式例外仍需用 assert_protected 检查已认可区。该函数仅适用于相同面索引，不同拓扑先按父面对应或同相机投影比较。诊断模式 diagnostic=True 以问号标记未决父面，不能作为打印数据。底层 workflow.py 可单独运行，生产前还需将上述分层校验纳入调用方。

## 解析圆柱样件

另装 networkx、lxml 后运行 python sample_test.py 输出目录，目录须存在，文件须不存在。圆柱直径 24 mm、高 30 mm，10 至 18 mm 为棕色带，另出 80% 版。core3mf.export(m,key,mapping,target) 只适用于已验证分区的单件小样。mapping 使用大写 #RRGGBB。写入 3MF Core 基础材料，未配置耗材槽、机型、支撑或摆盘。自检逐面颜色和几何，trimesh 独立回读仅验证体积与闭合。切片器可能忽略基础材料。

## 可见性和分界漂移

对 trimesh 原始索引网格以 patches.regions 取两组不同参数的几何候选。用 drift.drift(mesh, source_edges, alt) 计算第一组边到第二组任意分界的曲面边中点图距离。交换两组再测，注意邻近无关分界也会使距离变小。距离不代表语义正确性。

在 Blender 后台运行 blender -b --factory-startup --python-exit-code 1 -P seam_rays.py 验证遮挡测试。可追加 -- source.npz query.npz result.npz，目标使用新路径。source 的 a、f 为顶点与三角面，query 的 edges、pairs 分别为同一原件的共享边顶点号、相邻面号（均 N×2），directions 为指向相机的单位向量（K×3）。输出 seen 为 N×K 布尔矩阵。仅记录两个朝前面内采样点均为最近命中的情况，无法证明整条边可见。

用 python alignment_test.py 运行分区对齐测试。alignment.compare(mesh,a,b,limit) 要求同一索引网格及两份逐面区域号。仅认可双向面积过半的区域对应，负号为未知。返回对应表和两个方向的邻接序号、状态数组。0 表示同对区域间分界在指定图距离内，1 表示超过距离或对应区域不相邻，2 表示两侧在备选分区映射至同一区，3 表示对应不明确。状态 2 可能来自过分割，也可能来自漏分，必须结合部件结构和原色判断。0 仅说明参数变化下相对稳定。

用 python consensus_test.py 自检。consensus.cores(mesh,variants,margin) 取多次几何分区在同一原始面上的双向面积多数对应交集，并从分歧面、开放边、非流形边和分界两侧向内退让。margin 与模型单位一致，距离按面中心邻接图估算。输出 -1 必须保留为未决。consensus.evidence(mesh,ids,rgb,clear) 在同区两面均至少两视角可见时检查原色与几何，返回 -1 未观测、0 均弱、1 仅折角、2 仅色度变化、3 两者都有。输入 clear 为逐面可见视角数量。暗部色度易失真，须与原图对照。候选内部可能仍含多个语义，禁止直接用这些结果批准打印。

独立纹理层使用 texture_layer.trace(mesh,core,rgb,clear,solo)，原色范围 0–255，clear 和 solo 是相同投影条件下整件和隔离可见次数。返回逐邻接状态及线段组号。0 表示未触发，1 暗部，2 曝光不足或遮挡，3 折角，4 短线，5 连续纹理候选。默认最短总长为 1 个网格单位。用 python texture_test.py 运行合成测试。保留原始纹理与所有状态，不把候选线当成闭合分区。色度相同的明暗图案可能漏检，遮挡和印花同时出现时须复核。

用 islands.islands(mesh,core,rgb,clear,solo) 在可见核心内沿低对比邻接面搜索连通区域。只对返回的 rows 中的区域做复核，group 本身包含未筛选区域。uncertain 涉及无证据边界，branch 存在分叉，light 可能仅有明暗差。对 chroma 用 islands.context(mesh,group,rows,rgb) 对照近邻与外围。possible_hole 表示轮廓围住的底色也可能被识别成图案，需核对原始纹理。环数随网格密度调整。运行 python islands_test.py 自检。

## 一次运行回归

在独立 Python 环境安装 requirements.txt 中的依赖，执行 python scripts/run_tests.py --blender /path/to/blender。省略 --blender 会跳过射线测试。请勿启用 Python 优化模式。测试不读用户模型。

按原始面角索引读取 UV，不能用缝合后的顶点号替代。uv_probe.sample 接收 N×3×2 的 UV 和 RGB 图像，返回每面旧式 4 点和加密 21 点双线性采样。分块调用以限制内存。spread 是归一化 RGB 各通道极差的欧氏范数及最低 RGB 总和。色差只能标记需要检查的面，不能用来判定同一面里的部件数。跨贴图重复或镜像边界需要另外处理。
