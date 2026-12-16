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
