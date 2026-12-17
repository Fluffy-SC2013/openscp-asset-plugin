# ASSET-7 · Lot 绘制和入口照明

已验证 Blender 5.1.1 与 SC5 Asset Editor 1.35.9 完整版。插件在独立 Blender 后台进程加载，无需替换当前安装。建筑专用版与完整版同名 ny_facade，前者缺少地块和灯光模块。插件资源不进入 Git。

~~~powershell
python concept/agent.py site v006 --plugin-root 'D:\ea-games\simcity_offline\entity\new-version\SC5 Asset Editor 1.35.9' --site concept/site.json
~~~

输入为生成器 v006 场景和一份 JSON。命令重建原生材质，向临时副本添加地块和灯具，每次追加新目录。在 OpenSCP 中直接选择 native.blend 指向的单个 oracle.blend。其余文件仅用于审阅与复现。沿用 full 的观察模式，只报告面数超限。专业用户可用完整版打开 oracle.blend 手工修改。重新运行从 v006 开始，不继承手修。

## 可编辑参数

- size_m 为地块宽和深，单位米。样例 95 × 152 与本机 Oracle 项目尺寸一致。模型在地块中心，未套用用户工程中的模型位移、街道方向或原有物件。
- resolution 为 256、512 或 1024。tiles 为底材和四个区域的图案编号（0 至 15）。样例依次是方砖、草地、浅色混凝土、碎石和联锁砖。
- paint 按数组顺序写入。rect 为相对地块中心的 [左,下,右,上] 米坐标，后写覆盖前写，region 0 恢复底材。当前仅实现矩形。入口铺装是可视地表，不会生成行人路径。
- lighting.anchors 指向生成器的两块雨棚。沿长轴按 offsets_m 放置暖色下照聚光灯，灯位在雨棚下方 0.15 米。color 为线性 RGB，intensity 为插件原生强度，radius_m 与 length_m 控制范围。与墙面窗灯独立。Blender 仅近似表现光强。

## 直接导入与检查

用 lot_create(fit=False) 建立独立矩形 Lot 并关联楼体，lot_paint.store 和 refresh 将五值遮罩写入 Blender 网格，lights.create 将灯绑定到楼体。保存前打包资源。site 命令只交付一个可独立使用的 .blend，配方、报告和预览留在输出目录。原有 full 和 export 命令仍可用于独立模型导出。

OpenSCP 的 mod_flow_assets.rs 调用建筑转换和 blend_scene::initialize 两条读取路径。extract_blend.py 读取可见网格，blend_native/dump.rs 从楼体中过滤地块。extract_scene.py 独立读取可见的 ny_lot、ny_lot_regions、ny_lot_mask、ny_native_light 和 ny_native_settings。地块和灯必须在当前视图层可见。场景读取失败时建筑仍可能导入，因此要单独检查场景。

实测参照《中国银行.blend》读取到 1 个 Lot、54 盏灯、22 个道具、1 个效果。Oracle R3 单文件隔离读取到楼体、1 个 95 × 152 米 Lot、512 × 512 遮罩、五个区域和四盏聚光灯。两份场景均无提取错误。site 命令会在 Blender 重开文件并对照配方核验遮罩、尺寸、区域图案、楼体绑定和灯位。上述 OpenSCP 源码脚本对照另行执行，尚未确认桌面端完整导入及游戏内显示。

## ASSET-8 原版灯光普查与周边照明

~~~powershell
python -X utf8 concept/light_census.py 'D:\ea-games\simcity_offline\SimCity：Cites of Tomorrow\SimCityData' 'D:\rust\packages\fluffy-open-scp\investigation\sc5-asset-packager-0.8.0\engine' tmp/census-new.json
~~~

输出文件使用独占创建。递归读取 13 个 package，按文件名忽略大小写排除 000、openscp、sc5 前缀。以 PROP 分组低位 C000、包围盒和 LOD1 引用筛选 6068 个模型候选，1645 个直接声明光源。不展开父级继承、附属道具或 C600 变体，不代表独立楼栋数量。按灯计权，缺失值不补零。报告中 n 是各参数有效数量，另列均值、中位数、P10、P90 和裁切档频数。

|类别|数量|平均外半径 m|内半径 m|长度 m|漫反射|镜面|Max 数量|
|---|---:|---:|---:|---:|---:|---:|---:|
|LINE|9705|13.89|2.11|47.61|1.69|0.96|9532|
|POINT|10955|18.68|2.50|28.88|1.77|1.00|10562|
|SPOT|6270|10.05|2.33|22.06|6.17|1.01|5969|
|商业近楼体线光|798|9.40|1.77|36.63|1.62|0.96|782|
|低位下射灯|1504|5.46|1.54|8.07|5.32|1.00|1408|

- site.json 的 perimeter 取商业组 42E1C000 中本地 Z 在 0 至 6 米且方向 Z 分量绝对值小于 0.1 的 1664 条线光。按原插件局部 -Z 延伸约定，测量线段中点到同高度 LOD1 三角形截线的最近距离。847 条可测，取距离不超过外半径的 798 条作为默认值样本。截线可能来自柱子、内墙或挑檐，平均距离 3.69 米仅为布灯参考。高度用均值 3.43 米，结构模式按实际柱间净宽缩短并内移灯带。
- 入口按本地 Z 在 (0,8] 米、方向 Z 小于 -0.9 的 SPOT 均值设置，实际安装高度跟随雨棚。两类灯均用众数 Max。裁切档独立于外半径。原插件无法设置体积光与衰减起点，本轮仅统计。删除 perimeter 可保留纯入口照明。

## 结构补光 · ASSET-9

默认启用 lighting.perimeter.structure。structure_lights.analyze(vertices, faces, line) 输入世界坐标米制 Vector 顶点和多边形索引。仅传建筑主体，排除地块、植被和装饰。site_adapter 将结果转换为原生灯，Studio 仅输出建议方案。

1. 从最长水平边估计建筑主轴，转入局部坐标。沿正负 X、Y 四向以 0.5 米步长取第一层表皮。输出时转回世界坐标。
2. 柱廊在距底 3.43 米处向墙外偏移，以向上射线验证遮盖。表面深度跳变、露天或柱子将连续区间切开，两端退让后生成横向 LINE。有入口锚点时跳过与入口灯重合的灯带。
3. 逐高度检查两肩突出超过 1.5 米的凹区。宽度达到 2 米、连续切片中心偏差小于 1 米时合为竖向 LINE，单片候选用 POINT。默认高度步距 4 米，Studio 采用配方层高。
4. 过滤穿模、采样最小净距低于 0.25 米、超半径或中心过近的候选。site.placement 记录高度、深度和净距。保存重开核对方向、颜色、强度、内外半径、长度、镜面和裁切档。

该规则判断几何遮挡，未计算真实照度。复杂曲面、斜墙、狭长天井和彼此遮挡的多楼体可能漏检。入口 SPOT 仍用可选的 lighting.anchors 指定部件，默认 Oracle 配方显式指定两个雨棚。其他建筑可去掉 anchors。删除 structure 会回到旧版 Oracle 环绕模式。原生 LINE 的 Blender 载体是 POINT，使用 ny_native_settings.kind 保存类型，ny_cull_distance 保存裁切档。旧读取器可能丢失这两项。--point-strips 仅用于点阵近似。

停车场、多边形笔刷和白模 UI 见 [STUDIO.md](STUDIO.md)。
