---
name: openscp-building
description: Build SimCity LOD1 buildings from uploaded reference images with the bundled OpenSCP and SC5 workflow. Use for Oracle HQ, 参考图建模, native façades, lots and automatic lighting in this project.
---

# OpenSCP 建筑制作

从解压目录根运行。用户给参考图要求制作建筑时，默认交付能在 OpenSCP 导入的完整原生 .blend，连同建筑、入口、屋顶、SC5 材质及窗、地块铺装、结构自动补光和预览。不要要求用户逐项提醒。按用户语言回复。

## Oracle HQ

- 完整原件在 Oracle-HQ/Oracle-A.blend 至 Oracle-F.blend。用户需要复现整套时运行 `.\ASSET-Oracle.cmd --quiet`，要单栋或子集则运行 `.\ASSET-Agent.cmd hq EF` 等。读取新目录 checks.json 并检查对应渲染。A–D 保留手动定尺，E 为连桥双塔，F 为弧形楼。逐栋使用原配方，保留双入口、每栋五区地面、结构扫描灯光及全部原生窗。
- 已验收的 HQ 原件、配方及检查表不得被变体覆盖。其他建筑不要套用 HQ 的固定尺寸、窗口数或灯数。

## 新参考图

1. 直接查看用户上传的图。识别每栋主体、用途、密度、比例、立面节奏、层级变化、凹口、柱廊、入口与雨棚、屋面设备、地面和停车布局。多栋街景只量指定对象。若上传图可作为文件读取，将副本放进独立的 tmp 子目录。仅有聊天图时也可从画面取点，将测量和依据写进配方，无需用户另填参数。
2. 读 SCALES.md、STUDIO.md 和 concept/budgets.json。每栋另存 UTF-8 JSON，写入 measurement、scale.type、校正后的 scale.ratio 三项宽深高和参考图依据。明确哪些维度依靠游戏样本，缺失的视图不要虚构。可用 scale.anchor_m 指定一个已知尺度。用户指定的游戏尺寸优先。使用 `.\ASSET-Agent.cmd scale tmp/project/recipe.json` 核查档位、尺寸、层高、层数及警告。包装脚本使用 Blender 自带 Python，推荐校正后的比例。scale.views 需要另装 Pillow 的 Python，可用 python concept/agent.py。
3. 参考 concept/apartment.json、studio_custom.json、state17.json 选用或修改轮廓。常规生成使用 `.\ASSET-Agent.cmd model tmp/project/recipe.json --native`。按参考图设置 components、parking、plates 和入口。原生版会创建 Lot 和灯光。检查地面轮廓、停车标线、入口连接和照明覆盖。需要定制地面时参考 SITE.md 和 concept/site_adapter.py。
4. 若轮廓或建筑组合超出现成预设，直接在新工作目录编写或扩展生成器。参考 concept/build.py、hq_wings.py、oracle_hq.py 的几何与布景实现，以及 studio_native.py、full_native.py 的 SC5 分面赋材质、窗、门和地块绑定。用 site_adapter.attach、structure_lights、check_reopened 验证灯具、遮罩和楼体归属。不要以简单方盒代替显著的弧形主体、错层或架空连桥。
5. 打开输出的三视图和原生预览，与参考图逐项对照并修正。核对 native.output 下 audit.json、surfaces.json、地块、灯光、材质及 LOD1 三角面预算。失败时检查日志并修正后重新生成，不得靠关闭预算、去掉地面、删光灯或更换为非原生材质通过。交付 native.file 指向的 .blend、预览和配方，报告必要的推定。常规流程不修改游戏安装或用户存档。
