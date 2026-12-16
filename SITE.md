# ASSET-7 · Lot 绘制和入口照明

已验证 Blender 5.1.1 与 SC5 Asset Editor 1.35.9 完整版。插件在独立 Blender 后台进程加载，无需替换当前安装。建筑专用版与完整版同名 ny_facade，前者缺少地块和灯光模块。插件资源不进入 Git。

~~~powershell
python concept/agent.py site v006 --plugin-root 'D:\ea-games\simcity_offline\entity\new-version\SC5 Asset Editor 1.35.9' --site concept/site.json
~~~

输入为生成器 v006 场景和一份 JSON。命令重建原生材质，向临时副本添加地块和灯具，每次追加新目录。输出位置见 native.output。沿用 full 的观察模式，只报告面数超限。专业用户可用完整版打开 oracle.blend 手工修改。重新运行从 v006 开始，不继承手修。

## 可编辑参数

- size_m 为地块宽和深，单位米。样例 95 × 152 与本机 Oracle 项目尺寸一致。模型在地块中心，未套用用户工程中的模型位移、街道方向或原有物件。
- resolution 为 256、512 或 1024。tiles 为底材和四个区域的图案编号（0 至 15）。样例依次是方砖、草地、浅色混凝土、碎石和联锁砖。
- paint 按数组顺序写入。rect 为相对地块中心的 [左,下,右,上] 米坐标，后写覆盖前写，region 0 恢复底材。当前仅实现矩形。入口铺装是可视地表，不会生成行人路径。
- lighting.anchors 指向生成器的两块雨棚。沿长轴按 offsets_m 放置暖色下照聚光灯，灯位在雨棚下方 0.15 米。color 为线性 RGB，intensity 为插件原生强度，radius_m 与 length_m 控制范围。与墙面窗灯独立。Blender 仅近似表现光强。

## 接口与检查

1. lot_create(fit=False) 使用原生矩形 Lot，自动关联选中楼体。使用 lot_paint.store 和 refresh 批量写入五值遮罩，绕开交互笔刷事件。保留 oracle.lotpaint.json 可编辑标签及 oracle.lotmask.png。PNG 的四通道是区域标签，不能当作普通透明贴图。
2. lights.create 维护父子关系与所有者。native_asset.native_export 生成同名 GLB、LOTM、原生地块 .lot.package 和 .lights.json 等配套文件。逐灯核对矩阵方向、位置、归属和清单哈希。只处理本次生成的灯，已有工程的灯不能直接重复叠加。
3. 原生地块选择器含边界权重。由 nativeLots 的 maskRgba 恢复标签，与输入逐像素对照。再按地块比例重采样到工作台 assets/lot/authored/ground.json 和 mask.rgba。保留从负 Y 起始的行序，OpenSCP 构建时再反转。ground.fragment.json 是待合并字段，不能替代 asset.lot.json。
4. 重新加载保存的场景，验证可编辑遮罩、建筑绑定、灯具父级和工作台遮罩字节数。site.png 与 lights.png 是 Blender 预览，独立 Lot 及灯光不直接体现在建筑 GLB 中。

## OpenSCP 兼容边界

本机 OpenSCP 源码中 asset_build_m1/package.rs 的 read_scene_document 在有模型路径时调用 scene.rs 的 merge_sidecar_manifests，后者读取同名 .lights.json。前端使用哈希命名模型时要同步文件名，且已有灯具需要去重。scene.rs 通过 editor.workbench.lotStyle.authored 选择自绘地面，stages.rs 从项目读取地面像素并结合场景参数构建。原插件的 .lot.package 不等于完整可安装建筑。

本次只提供独立试验包。没有写入原工程、部署游戏或验证 OpenSCP 自动导入。下一步应在项目副本上实现位置变换、按稳定标识合并已有灯具、同步地面字段，再验证编辑器重新打开和游戏昼夜表现。
