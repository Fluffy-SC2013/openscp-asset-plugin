# ASSET Studio · OpenSCP Asset Plugin

## Windows · Oracle HQ

[快速开始与六栋验收表 / Quick start](GAME.md) · [Oracle HQ 预览 / Gallery](Oracle-HQ/Oracle-HQ.png)

解压完整包，在 Codex 中打开解压后的根目录，上传参考图并说「按图片制作 OpenSCP 游戏建筑」。Codex 读取参考图、校准游戏尺寸、建模、配置 SC5 原生材质和窗户、绘制地面并自动布光。成品为含建筑与场地的 .blend。完整原件在 Oracle-HQ 目录，双击 ASSET-Oracle.cmd 可重新生成全部六栋。

Extract the full Windows archive, open its root folder in Codex, attach your references and ask for an OpenSCP building. Codex handles measurements, modeling, native SC5 materials, lot painting and lighting. Oracle-HQ contains the six original scenes. Run ASSET-Oracle.cmd to regenerate them.

可选的双语工作室需要带 Tk 的 Python。执行 `python -m pip install -r requirements.txt`，双击 `ASSET-Studio.cmd`，顶栏切换语言。生成预览后点击「导出原生版」。

For the optional bilingual UI, install Python with Tk, run `python -m pip install -r requirements.txt`, launch `ASSET-Studio.cmd`, select English, build a preview and choose **Export native**.

## 早期概念验证记录

第一个可验收的用户故事是「把三张 Oracle 参考图交给 Agent，看到三视图，要求只改圆塔，再交给建模师修入口，最后在 OpenSCP 中验证昼夜效果」。当前支持从参考图人工提取配方、无界面构建、版本检查和 Oracle 整楼原生导出。下文中审批、手修合并及 MCP 仍为提案。

## ASSET-9 · 白模工作室

双击 [ASSET-Studio.cmd](ASSET-Studio.cmd) 打开本地 Python 界面。参见 [参考图、Agent 配方和组件](STUDIO.md) 及 [通用结构补光](SITE.md)。

## ASSET-7 · Lot 和入口照明

[场地配方、CLI 命令与兼容边界](SITE.md) 说明如何使用 1.35.9 完整版生成带 Lot 和灯光的单个 .blend，直接在 OpenSCP 中选择该文件。

## ASSET-6 · R3 比例及夜景反馈

R2 已经由用户在游戏中确认可载入。R3 从 v005 派生 v006，尺寸参数仍按基准模型填写，model_scale=2 后得到首层 10 m、标准层 8 m，含前后雨棚的包围盒为 66.88 × 136.78 × 67.08 m。建议按原朝向布置 90 × 152 m 地块。保留用户原 55 × 68 m Lot，未修改道路、路径或入口数据。圆塔西侧和南侧新增两组四扇玻璃门。原先夜景过亮的 Office_surfaces_020 已移除，改用 R2 中央屋面 Commercial_surfaces_003。游戏夜景需复测。

已有 v006 时用 python concept/agent.py full v006。由 v005 重建时用 python concept/agent.py build-full，此命令保留超限报告并继续全贴图测试。常规 build 和 validate 按预算拒绝超限模型。R3 源网格 4012 三角面，原生导出 21272 三角面，尚未做预算优化。

测量脚本 concept/measure_pitch.py 依赖本机 OpenSCP 的 LOD 普查表及原版游戏包。取商业组 42E1C000 中与参照大厦同类的两个主要父类样本，楼高至少 40 m。按 XY、材质及 U 对齐竖向顶点，取跨度至少 12 m 且 V 跨至少两个周期的边，以高度差除以 UVTop 纵向周期数。每栋取出现至少四次的众数。44 个样本中 30 个在 6–10 m，中位数 6.16 m，原版商业大楼 F75FA105 为 5.97 m。材质重复可能包含装饰或多排窗，不能视作精确楼板标高。样本保留异常值。

## ASSET-5 · 全楼原生贴图测试版

运行 `python concept/agent.py full v005 --plugin-root tmp`。从未减面的 v005 场景派生独立目录，保留原有玻璃内退、横带、柱廊和屋顶。用 1.35.9 原生办公幕墙、石材和金属贴图覆盖所有面。full 模式仅记录三角面预算，仍检查预期窗数、原生导出警告、GLB 与 LOTM 一致性、接地开口及 GLB 回读。原 export 命令继续执行 4000 面限制。

交付使用同一输出目录的 oracle.lotm、oracle.glb、oracle.native.json。oracle.blend 已打包资源。v005 全楼导出实测 516 扇窗、20068 三角面。回读预览只反映 Blender 导入 GLB 的效果。OpenSCP 与游戏验证由用户执行。

## ASSET-4 · Oracle 整楼原生导出

~~~powershell
python concept/agent.py export v005 --plugin-root tmp
~~~

使用解压后的 1.35.9 中文建筑版。命令校验源版本，在后台 Blender 副本按楼层重建外壳，移除重复交界面，合并为单个对象。横带与玻璃齐平，柱子截面简化为四边形。保留两个凹口，短立面四排共 32 扇原生窗，其余立面使用连续色带。只支持当前 Oracle 生成器的构件命名、层数及凹口布局，不能直接处理任意手工模型。

成功时读取 JSON 的 native.output。每次生成独立目录。保留同批 oracle.glb、oracle.lotm、oracle.native.json，供 OpenSCP 导入验证。proxy.blend 是导出副本。preview.png 和 front.png 来自全新进程回读 GLB，夜景以游戏内效果为准。

v005 源模型 3506 三角面，单网格副本 1542 面。原生主体双面 3084 面，窗户相关增量 864 面。最终 3948/4000，剩余 52。以 native.remaining 为准。audit.json 记录 GLB、LOTM v9 各组和重新导入的三次计数，校验接地开口、内嵌与独立 LOTM 一致性。未完成游戏内验收。失败时可能保留诊断文件，只使用命令返回 ok 为真的批次。

## ASSET-3 · Agent 命令行

在仓库根目录运行。依赖 Python 3 和 Blender（验证版本 5.1.1）。可设置 BLENDER_PATH。每次运行使用独立后台进程，正常命令输出单行 JSON，检查退出码与 ok。无需选择对象、模拟鼠标或打开面板。

~~~powershell
python concept/agent.py inspect v004
python concept/agent.py build
python concept/agent.py validate v005
python concept/agent.py sample v005 --plugin-root tmp
~~~

- inspect 校验快照哈希，重开场景核算地面、离地底面和三角面。validate 另执行 Blender 网格检查。适用范围为本生成器输出的静态网格，平地 Lot 假设 Z=0。
- build 按下文顺序追加一版，并重新打开验证。以返回的 revision 调用下一步。已有 v005 时再次构建会新增版本。设 open_ground 为 true 时，生成阶段省略接地盖面。审批前比较 ground_faces、elevated_bottoms 与 remaining。
- sample 需要完整的 1.35.9 发布包解压到可信目录，--plugin-root 指向包含 ny_facade 的目录。仅提取 Wing.2.glass 端墙弧面，在内存副本调用 apply_surface 与 native_export。按面法线和位置选取八块面，每块一窗。导出至独立临时目录，核验窗数和 GLB、LOTM 文件长度。样件材质不回写源文件。
- triangles 是全楼静态三角面，sample_triangles 是独立样件原生导出量。实测 8 个四边形从 16 个三角面增至 248 个，整楼贴图前需评估导出增量和 32 网格限制。尚未在游戏内确认。

## 基线与版本控制

**白模 → 多轮局部细化 → 游戏原位贴图 → 导出复核**。每轮从指定父版生成候选，保留同机位预览、变更依据、配方、脚本、模型、几何摘要和面数差异。只有经审阅的候选才应成为下一轮基线。回退时选旧版本为父版，保留后续历史。贴图阶段应固定已批准的几何，拓扑变化时标记相关 UV、图集和夜景检查失效，重新验证后再发布。

|版本|依据|静态多边形|三角面|
|---|---|---:|---:|
|v001 体量基线|初版含预览材质|1992|7356|
|v002 细化候选|补图红线，负 X 侧第 2 至 5 排露出圆塔，保留上下横带|1971|7188|
|v003 LOD1 候选|办公楼预算 4000 三角面|957|3192|
|v004 LOD1 候选|端墙弧形凹口、侧入口、屋面设备|1112|3656|
|v005 LOD1 候选|去除 25 个接地封底，保留 41 个离地底面|1087|3506|

当前原型在 tmp/oracle-redwood/vNNN 下追加快照。空目录下连续执行六次依次使用 blockout.json、refinement.json、lod1.json、details.json、open_ground.json 和 oracle.json。此后使用 oracle.json，其中 parent 显式指定比较基线，当前为 v005。生成前校验父版文件哈希。此阶段仍按完整配方重建，父版用于校验和比较，不自动继承手工编辑。不要原地改动快照。Git 忽略 tmp，清理前需另行备份手修模型。后续增加审批指针、手修合并和独立的贴图版本记录。

## ASSET-1 · 当前仅开发 LOD1

常规建筑以 LOD1 为基准，默认目标依次为 100%、60%、30%、15%，各档独立计算。下表是分类三角面上限。未来生成远景时，比例目标不得超过分类上限。地标和特大型建筑按表收紧远景。现阶段只读取第一档，不生成或组装多 LOD。

|类别|LOD1|LOD2|LOD3|LOD4|
|---|---:|---:|---:|---:|
|低层住宅、小型商铺|1000|600|300|150|
|普通住宅、商业建筑|2500|1500|800|400|
|高层住宅、办公楼|4000|2500|1200|650|
|大型地标建筑|8000|4000|2000|1000|
|特殊大型建筑|12000|6000|3000|1500|

预算来源为 [budgets.json](concept/budgets.json)。Oracle 暂归 office。v003 合并无凹口层的圆塔与长翼外轮廓，初版圆周 64 段降为 32 段，柱子 12 段降为 8 段。v004 增加 464 个三角面，余量 344。end_recess 控制 +Y 端墙第 2–5 排。估算宽 13.6 m，边缘内退 2.6 m，弧心处相对原墙面内退 0.95 m。end.png 对照两处凹口。超限时保留诊断快照并返回失败。统计包含内部面，排除摄影棚，游戏原生导出仍需复核。

## 一份资产，两种操作方式

|阶段|新手或 Mod 作者|专业建模师|
|---|---|---|
|起稿|把参考图和用途交给 Codex、Antigravity 或 Claude Code，确认轮廓和估算尺寸|打开已有工程，选定建筑主体，指定比例尺、原点、入口和保留区|
|调整|看正面、背面、俯视图，提出「圆塔再高一层，长翼和门厅不动」|在 Blender 面板按构件定位，选面读取参数，逐通道改窗型、材质、UV 和夜景|
|交接|查看变更清单、冲突和前后图，接受或回退|锁定手修部分，必要时将生成构件转为手工网格，保留撤销|
|交付|获得同批导入文件和中文检查报告|定位出错的对象及面，检查预算，选择原生或静态导出|

主面板建议保留现有选面工具，另加「资产项目」页，显示当前版本、锁定构件、待接受变更和验证结果。新手可以完全通过 Agent 与输出目录完成预览。第一版无需在 Blender 内做聊天窗口或配置模型密钥。

## 本地调查与取舍

- 发布包 OpenSCP Building Editor 1.35.9 zh-CN 的 ny_facade/__init__.py 声明 Blender 4.2 起。以此建筑分支作为首个兼容目标。保留 channels、mesh_tools、uv_tools、native_asset、export_asset 的职责。原生路径包含浮雕、假内景和夜景，静态 PBR GLB 单独验收。
- SC5 Asset Editor 1.23.7 同名模块，另有 lot_native、lot_paint、decals 等。两者功能范围不同，版本号不足以推断继承关系。按独立进程加载，先对照建筑样例，再决定是否接入地块。原插件和资源没有复制进版本控制，分发前需核对授权。
- 1.35.9 的 native_asset.py 从 context.selected_objects 取目标，拒绝非建筑、投影贴片等，限制 32 个网格。native_export 支持 single_sided_overlays 和 physical_room_aspect，1.23.7 同名函数签名更短。适配器按能力选择参数，缺失能力明确报错。
- 在 Blender 5.1.1 禁用自动执行读取「原版建筑比例尺.blend」。米制、倍率 1，共 15 对象。Asset 世界包围盒约 68.856 × 65.624 × 161.483 m，Z 从 -1 至 160.483，1612 个多边形，1 个材质槽，UV0、UV1、UVBase、UVTop。地块约 76.856 × 73.624 m。排除测试立方体和效果预览。这里只校准单位和检查流程，单栋样本无法确定通用地块、面数或层高标准。

## Oracle Redwood 样板

图 2 的圆顶直径约 205 像素，建筑全长约为直径的 2.1 倍。图 3 和图 4 显示圆塔高于长翼，横带环绕深蓝绿色玻璃，首层退入柱廊。地图标记、文字和摄影测量扭曲均不建模。绝对尺寸缺少实测锚点。

取直径 D = 32 m，半径 R = D/2，圆心为原点，长翼沿 +Y，最远至 3.25R，底面 Z = 0。门厅 5 m，上部圆塔暂取 7 排、长翼 6 排，每排 4 m，白带 0.52 m。初版圆周 64 段，翼楼内弧和圆塔共用采样点。参数见 [oracle.json](concept/oracle.json)。改直径会缩放平面，层高独立。

实测 v001 概念模型 33.44 × 68 × 33.54 m，51 个建筑网格，1992 个多边形。Drum、Wing、Lobby 分组，Studio 仅供渲染。仍需校正背面凹口、屋面设备、入口和玻璃分格。存在内部接触面及门厅体块相交，普通材质用于看比例，未制作原生通道。与原版比较时应先统一三角化和隐藏面处理口径。

在项目根目录复现，使用独立进程。每次生成独立版本，手工编辑前请另存副本。

~~~powershell
& D:\blender\blender.exe -b --factory-startup --python-exit-code 1 -P concept/build.py
~~~

## 拟议的 Agent 接口

先以本地 CLI 和 JSON 实现一条可测试路径，再给支持 MCP 的客户端封装相同命令。LLM 负责识别建筑特征、解释歧义和提出参数变更。确定性生成器负责顶点、面、UV、原生材质和检查。客户端只传结构化数据，禁用任意 Python 执行入口。

1. inspect 读取场景快照，返回单位、对象 ID、尺寸、通道、插件能力和版本。首次接管旧文件时默认保护既有网格。
2. plan 输入版本化配方，记录米制参数、参考图对应关系、估算项、构件 ID、材质语义、锁和基础版本。返回影响范围和错误。配方只允许已注册的生成器和字段。
3. build 在独立 Blender 进程生成候选版本。preview 输出固定机位图、包围盒、三角数和差异。后台进程只处理已保存快照，打开中的工程通过插件主线程接受候选。
4. apply 校验基础版本及构件几何指纹。手修冲突返回 LOCKED_PART 或 STALE_REVISION，保留旧结果。按稳定 ID 替换受影响构件，面编号仅供当次定位。接受一次修改对应一次撤销。
5. validate 在临时副本排除摄影棚、辅助物和地块，清理内部面，按材质及语义合并并保留来源映射。检查单位、法线、退化面、UV、图集、夜窗和对象数。禁止静默丢弃超限网格。
6. export_native 在隔离上下文选择已验证副本，调用现有导出器。按批次保留 GLB、同名 LOTM 和附属文件。导入 OpenSCP 后验收，游戏 package 另行处理。

例如「圆塔加一层」的拟议请求如下。响应必须报告圆塔总高预计从 33.54 m 增至 37.54 m，长翼和门厅几何摘要应保持不变。

~~~json
{"op":"plan","asset":"oracle-redwood","base_revision":1,"changes":[{"part":"drum","field":"rows","value":8}]}
~~~

## ASSET 待办草案

|顺序|交付|通过条件|
|---|---|---|
|P0-1|比例基准与三视图（已有原型）|重开模型，检查包围盒，补充真实长度锚点和背立面校正|
|P0-2|验证原生出口|直墙和弧墙各做一个有窗样块，比较面板与后台导出的几何、通道、亮窗数，导入 OpenSCP 核验|
|P0-3|Oracle 游戏用副本|处理相交面、分段 UV 和弧面接缝，合并至 32 网格以内，导入后核对尺度与昼夜|
|P1-1|跨 Agent 命令|三个客户端使用相同配方，比较规范化几何摘要，非法参数不写入工程|
|P1-2|专业面板交接|锁定手修门厅，给圆塔增层，门厅无变化，过期请求被拒绝，可撤销|
|P2|地块能力评估|在隔离环境验证 1.23.7 的地块数据与目标导入端，再确定扩展边界|
