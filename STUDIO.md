# ASSET 白模工作室

双击 ASSET-Studio.cmd 或运行 python concept/studio.py。Windows 需要 Python、Tk、Pillow 和 NumPy。后台建模使用 Blender 自带的 Python 与 NumPy。可设 BLENDER_PATH，否则查找 PATH 和 D:/blender/blender.exe。已验证 Blender 5.1.1。

## 工作流程

- 无参考图时选择建筑类型、尺寸、楼层和组件，点击「生成白模与三视图」。3D 视图用鼠标拖转、滚轮缩放。它按面深度近似排序，只看体量。透明楼梯和停车线请看渲染或打开 Blender。
- 有图时添加多张 PNG、JPEG 或 WebP，写下要求并点击「保存 Agent 任务」。程序复制参考图到本地独立目录，剪贴板中放入请求文本。粘贴到可访问该目录的 Agent 会话。界面不会把图片发给外部服务，也不会自行从照片测量尺寸。
- Agent 阅读参考图与 brief 后，将 recipe.json 另存为同目录新文件，调整参数，执行 python concept/studio.py 新配方路径。参考图路径相对于配方目录。界面通过「载入配方」打开结果目录的 recipe.json。每次生成都会在 tmp/studio 下新建版本，不改旧模型。
- 输出 blockout.blend、front.png、rear.png、top.png。report.json 包含按 budgets.json 验收的 LOD1 三角面、车位数、建议灯位。模型统计含屋顶组件与梯子，不含预览地面。灯位不会直接写成游戏灯。lot.json 供 site_adapter.raster 使用，地块坐标以自身中心为原点，长宽与楼体共用局部朝向。白模是设计阶段交付物，尚未接入通用原生建筑材质导出。
- 复现样例可运行 python concept/studio.py concept/studio.json 或 python concept/studio.py concept/studio_custom.json。回归测试运行 blender -b --factory-startup -Y --python-exit-code 1 -P concept/check_studio.py。

## 配方约定

宽 32–120 米，深 24–120 米，2–36 层，层高 4–10 米。rotation 单位度。box、court、step 是参数化模板。custom 的 plates 按起始楼层编号指定轮廓，首层必填。坐标相对于中心归一化到 [-0.5,0.5]，不用重复起点。一个楼层一个简单闭环，沿用至下一条记录。参考 studio_custom.json。

components 可选 fan、pipes、tank、escape。roof_xy 可按名称指定屋顶局部米坐标，例如 {"tank":[10,5]}。自定义轮廓需要检查组件支撑和间距。escape 是一张南向四边形，2 个三角面，程序生成交替梯段、栏杆和踏步的透明蒙版并打包进 .blend。自定义南墙有退缩时应关闭或手动移位。此处验证了 Blender 透贴，尚未验证游戏透明通道。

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
