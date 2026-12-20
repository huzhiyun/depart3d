---
name: depart3d
description: 在多色打印手办网格上复核部件语义、用受约束样条调整分界、让子层继承父级颜色并可逆并色。适用于有原始面索引和候选分界场的模型。实验版，不提供自动识别或切片。
---

# DePart3D · 手办语义分色

在 scripts 目录以装有 numpy、scipy、trimesh 的 Python 3.11+ 运行 python reviewed_test.py、python replay_test.py 和 python continuity_test.py。测试使用合成数据。不要以测试通过替代实际模型复核。

1. 保存原件摘要、变换、索引、UV 和原色。使用封闭定向网格。绑定时 source 应同时摘要原文件、顶点和变换。分别观察整体与去遮挡视图，注意前后景以及光照，保留不确定项。continuity.compare 只提议跨阴影保持同一材质，印花要独立判断。
2. 用 region_review.ledger 记录区域。origin 是唯一原始面号，regions 为有符号整数，负一表示未决。按部件/细节命名，原色另存。每个命名区至少两个不同观察角度和判断理由。混合区重新分区。只有独立复核后才填 reviewed，并记录 reviewer、independent_check。见 reviewed_test.py 的合成示例。
3. 对同一网格调用 reviewed.bind，按路径排序提供顶点数乘路径数的代价矩阵，最小值胜出。可由 pipeline.suggest 从核实的种子估算，传递所有 pending。面心与复核结论冲突或同分均须回查。面心相符不能证明整条边界正确，需另查轮廓、遮挡、细条和最小宽度。
4. 用 numpy.savez('proposal.npz', **vars(p)) 保存返回值。执行 python workflow.py inspect proposal.npz。复核后执行 python workflow.py freeze proposal.npz 已复核摘要 lock.npz，保留返回的分区摘要。指纹用于发现变化，不能证明人工批准。底层 CLI 可直接接收未绑定数据，生产流程必须先完成第 2、3 步。
5. 用 UTF-8 JSON 将每条路径映射到非空耗材字符串，每份最多四色。执行 python workflow.py paint lock.npz 分区摘要 palette.json painted.npz。换色时沿用 lock。输出为网格中间件，需另做打印格式转换、装配公差和逐层验证。不要覆盖旧件。

## 锁定部件、调整曲线与继承颜色

在生产分区冻结前先锁定父级部件归属。用多视角检查外袖与内袖、背带与上衣、肩甲与袖身等相邻结构。在相同面索引上保存父级标签、独立子层标签、原始 UV 和原色。同一标签可被多个分离的子面继承。未决区域不得自动获得耗材色。

对已经确认的结构边界，可先在可回退副本上调用 `edge_curve.smooth_curve(vertices, chain, edge_endpoints, amount=.095, max_shift=.13)`。使用毫米坐标，vertices 是 float64 XYZ 数组，chain 是有序不重复的开放链顶点编号，edge_endpoints 形状为顶点数乘 2，每个内部交点对应其所在原网格边的两端编号。闭环或岔口先拆成端点固定的开链。程序原位移动已有交点，固定两端，只在原始边上有界滑动。默认位移上限 0.13 mm 供试验，需按实际模型调整。禁止直接改写已冻结分区。修改几何后重算父面重心坐标和摘要，回查父面覆盖、法线方向、零面积、薄壁和装配干涉，再冻结新分区。单次样条测试不承担这些检查。

调用 `hierarchy.materialize(structure, detail, rules, colors)` 为同索引子面生成耗材字符串。structure 和 detail 是一维整型数组，负一表示未决父级或没有子层。rules 用子层编号索引，colors 用父级编号索引。默认上限四种耗材，整盘仍需另验。示例中外袖包边保留独立编号 8，并继承外袖颜色。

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

在独立 Python 环境安装 numpy、scipy、trimesh、networkx、lxml，执行 python scripts/run_tests.py --blender /path/to/blender。省略 --blender 会跳过射线测试。请勿启用 Python 优化模式。测试不读用户模型。

按原始面角索引读取 UV，不能用缝合后的顶点号替代。uv_probe.sample 接收 N×3×2 的 UV 和 RGB 图像，返回每面旧式 4 点和加密 21 点双线性采样。分块调用以限制内存。spread 是归一化 RGB 各通道极差的欧氏范数及最低 RGB 总和。色差只能标记需要检查的面，不能用来判定同一面里的部件数。跨贴图重复或镜像边界需要另外处理。
