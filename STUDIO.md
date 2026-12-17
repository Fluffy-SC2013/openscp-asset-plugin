# ASSET 白模工作室

双击 ASSET-Studio.cmd 或运行 python concept/studio.py。Windows 需要 Python、Tk、Pillow 和 NumPy。后台建模使用 Blender 自带的 Python 与 NumPy。可设 BLENDER_PATH，否则查找 PATH 和 D:/blender/blender.exe。已验证 Blender 5.1.1。

## 从定尺到原生版

界面生成预览后点击「导出原生版」，使用正在显示的已保存版本。修改参数后先重新生成。支持矩形、退台、凹形公寓、自定义楼板和弧面办公楼。需要 SC5 Asset Editor 1.35.9 完整版。SC5_PLUGIN_ROOT 指向包含 ny_facade 的目录，找不到时界面会提示选择。

Agent 示例沿用原公寓的宽、深、含水塔总高比例，用 R2 样本定尺。核对第一条命令的样本与警告后再建模。

~~~powershell
python concept/agent.py scale concept/apartment.json
python concept/agent.py model concept/apartment.json --native --plugin-root '包含 ny_facade 的目录'
~~~

返回的 output 是白模目录，native.output 是新建的原生版本目录。打开其中的 building.blend 可检查合并建筑、内嵌贴图、Lot 和灯具。preview.png 是保存重开后的 Blender 渲染。保留原版导出器生成的同批 GLB、LOTM 和诊断文件用于复核。只有命令成功返回才通过验收。audit.json 的 mesh_triangles 统计源网格，triangles 按 GLB 和 LOTM 实测，含背面、窗和透贴。surfaces.json 逐面记录原生图集和 UV。

普通楼按定尺档位选住宅、商业或工业立面，手动定尺默认住宅。入口优先放在朝局部 −Y、靠近中轴的墙段，需要至少 2 米长。转角和复杂凹口仍需检查通行空间。原生导出统一恢复地块局部朝向，预览旋转不会烘入游戏坐标。停车场保留原遮罩和偏心位置，使用沥青和浅色标线。灯光将雨棚下照与结构扫描分开处理，平直墙不强制生成条带灯。

## 17 State Street · 弧面办公楼

~~~powershell
python concept/studio.py concept/state17.json
python concept/studio.py --native '上一步输出的版本目录' '包含 ny_facade 的目录'
~~~

每次转换新建 native- 随机子目录。弧面塔楼沿用 tower.blend 单文件模式，含合并建筑、Lot 和原生灯具。此路径按 Blender 网格验收，未生成 GLB 实测。提交游戏测试只需这个文件。audit.json 记录三角面、各区覆盖与灯位，surfaces.json 记录每面贴图及 UV。原始 blockout.blend 保留独立组件和预览材质。两种材质表现不同，预览图不代表游戏效果。

弧面塔楼优先指定 height_m（含塔冠、设备）和 floors（含大堂的表现层数）。真实楼层 reference_floors 仅作资料。当前 17 State Street 保留原楼 42 层记录，游戏取 62 × 61 米名义轮廓、224 米总高、10 米首层和 26 排窗带。程序扣除大堂、塔冠与屋顶设备后反求标准层高，约 7.5 米。增减窗带不改变目标高度。标准层高超出 4–10 米会提示调整。未指定总高的旧配方仍按 pitch 生成。详见[原版尺度抽样](SCALES.md)。

tower.radius_fraction 是半径与短边之比，segments 控制圆弧分段，column_bays 用奇数保证正中留门，module_m 是窗格目标宽度。机房 plant 与其附属钢架 braces 可以开关。通用扫描可用 scan_parts 排除屋顶设备，structure.piers 指定有序柱心，雨棚使用 anchor_angle 指定灯列朝向。

## Agent 自动定尺

新任务通过「保存 Agent 任务」交给视觉 Agent。Agent 量取目标建筑的比例，调用 [自动定尺流程](SCALES.md) 输出尺寸和表现层数。也可直接点击「自动定尺」，选择用途并填写宽、深、高比例。已知档位可以只选具体样本。预览参数可继续手动调整。无 scale 字段的历史配方仍按原参数生成。

## 工作流程

- 无参考图时选择建筑类型、尺寸、楼层和组件，点击「生成白模与三视图」。3D 视图用鼠标拖转、滚轮缩放。可切换透视与正交模式，逐像素计算遮挡，滚轮缩放后用重置视角恢复。安装 moderngl 可用 GPU 预览窗带与材质分区。没有可用 OpenGL 上下文时使用 CPU 深度缓冲，仅显示基础颜色。旧版快照缺少分面材质和精确三角剖分，需要重新生成才能显示这些细节。透明楼梯和停车线请看渲染或打开 Blender。
- 有图时添加多张 PNG、JPEG 或 WebP，写下要求并点击「保存 Agent 任务」。程序复制参考图到本地独立目录，剪贴板中放入请求文本。粘贴到可访问该目录的 Agent 会话。界面不会把图片发给外部服务，也不会自行从照片测量尺寸。
- Agent 阅读参考图与 brief 后，将 recipe.json 另存为同目录新文件，调整参数，执行 python concept/studio.py 新配方路径。参考图路径相对于配方目录。界面通过「载入配方」打开结果目录的 recipe.json。每次生成都会在 tmp/studio 下新建版本，不改旧模型。
- 输出 blockout.blend、front.png、rear.png、top.png。report.json 包含按 budgets.json 验收的 LOD1 三角面、车位数、建议灯位。模型统计含屋顶组件与梯子，不含预览地面。灯位不会直接写成游戏灯。lot.json 供 site_adapter.raster 使用，地块坐标以自身中心为原点，长宽与楼体共用局部朝向。执行原生转换后才写入实际灯具。
- 复现样例可运行 python concept/studio.py concept/studio.json 或 python concept/studio.py concept/studio_custom.json。回归测试运行 blender -b --factory-startup -Y --python-exit-code 1 -P concept/check_studio.py。

## 配方约定

宽 32–120 米，深 24–120 米，2–80 层，层高 4–10 米。rotation 单位度。box、court、step 是参数化模板。custom 的 plates 按起始楼层编号指定轮廓，首层必填。坐标相对于中心归一化到 [-0.5,0.5]，不用重复起点。一个楼层一个简单闭环，沿用至下一条记录。参考 studio_custom.json。

components 可选 fan、pipes、tank、escape。roof_xy 可按名称指定屋顶局部米坐标，例如 {"tank":[10,5]}。自定义轮廓需要检查组件支撑和间距。escape 是一张南向四边形，2 个三角面，程序生成交替梯段、栏杆和踏步的透明蒙版并打包进 .blend。自定义南墙有退缩时应关闭或手动移位。原生转换将每层拆为 CUT_LADDER02 斜梯与 CUT_FENCE01 护栏两张平面，使用 NY_CutoutUV。游戏透明通道待实测。

## PlaceMaker 源码观察与取舍

只阅读用户提供的 placemaker-master.zip，没有运行模组或移植 C#。以下为压缩包内源文件名。

|文件|原实现|本项目采用的做法|
|---|---|---|
|BrushMask.cs、FillGraph.cs|网格笔刷维护边界、岛和孔。区域桶把侧接点投影到宿主边并切分，闭合街区边界|直接接收多边形和多个避让环，尚未实现道路拾取|
|LayoutEngine.cs、Inset.cs|沿最长直边建立坐标系，向内偏移，组合车位行、通道、横路、边缘车位与出入口并验证可达性|最长边定向、居中铺双排行列、排除边界和障碍截断的车位|
|SurfaceCells.cs|半平面切分保持单元凸性，焊接顶点和处理 T 接点，重标碎片，再合并同材质单元|在既有五区地块遮罩上直接写标签，避免为停车线增加建筑面数|
|GroundMask.cs、PaintRaster.cs|预烘焙覆盖范围，笔刷强度按材质独立量化|按像素中心采样选区和孔，保持单一标签，不模拟多通道混合|

下面的对象可以直接作为 site.json 的 paint 数组元素，单位为米。删掉 preset 即为普通多边形绘制。地块第一、第四区域对应材质由 tiles 指定。

~~~json
{"preset":"parking","polygon":[[-26,-10],[26,-10],[26,10],[-26,10]],
 "exclude":[[[-2,-10],[2,-10],[2,10],[-2,10]]],
 "region":1,"mark":4,"module_m":[3,5.8,6]}
~~~

module_m 依次是车位宽、车位长、车道宽。栅格中任何被排除的车位或相邻车道单元都会否决对应车位。精度受遮罩分辨率限制。停车场仅为视觉铺装，无车辆寻路、可达性或停车容量模拟。Studio 勾选后自动在楼前留出停车区，复杂地块由 Agent 编辑 paint。
