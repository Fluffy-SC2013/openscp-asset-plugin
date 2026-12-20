# OpenSCP · Oracle HQ

## 使用参考图

1. 完整解压到可写目录。安装 Blender 5.1.1，或把便携版放在 `blender/blender.exe`。支持通过 BLENDER_PATH 指定可执行文件。完整包自带 SC5 Asset Editor 1.35.9，源码检出时将 SC5_PLUGIN_ROOT 指向包含 ny_facade 的完整版目录。
2. 在 Codex 中打开包含 ASSET-Agent.cmd 的根目录，上传建筑参考图。可以直接说「按图制作这个建筑，交付 OpenSCP 原生版」。参考图判读由 Codex 执行。随包的工作流使用 Blender 自带 Python。默认交付包括定尺、建筑、门窗与细部、SC5 原生材质、Lot 铺装和自动照明。入口雨棚布置下照灯，结构扫描根据柱廊、凹口和遮挡布置线光与点光。
3. 使用 Codex 返回的原生 .blend 导入 OpenSCP。每次生成的模型、预览、诊断和配方都在 tmp 下的新目录中。

## Oracle HQ 六栋原件和重建

在 Oracle-HQ 文件夹中直接取用 Oracle-A.blend 至 Oracle-F.blend。每栋各带一块地面、五区遮罩、两个入口和四盏入口聚光灯。checks.json 记录原件校验值。details 内逐栋收录场地配方、逐面材质清单和完整灯位参数。A–D 保留原手动游戏尺寸，E 和 F 保留参考图取点、透视修正和 C2 样本定尺。

| 楼栋 | LOD1 三角面 | 地块 m | 聚光 | 线光 | 点光 |
|---|---:|---:|---:|---:|---:|
| A | 3420 | 95 × 152 | 4 | 15 | 0 |
| B | 3786 | 95 × 152 | 4 | 15 | 0 |
| C | 3985 | 95 × 152 | 4 | 15 | 0 |
| D | 3741 | 95 × 152 | 4 | 15 | 0 |
| E | 3940 | 184 × 92 | 4 | 4 | 0 |
| F | 3954 | 244 × 122 | 4 | 25 | 9 |

双击 ASSET-Oracle.cmd 全量重建。按需重建某栋可执行 `.\ASSET-Agent.cmd hq F`。输出在 tmp/oracle-hq-builds/HQ-*。核对 checks.json、六栋预览和对应 .blend。三角面按原 HQ 的 Blender 楼体 LOD1 网格统计，预算来自 concept/budgets.json 的 office 档。重建会重新进行逐面赋材质、地块绘制和灯光扫描，保存后重开验证。

需要逐项比较时，从解压目录用下列命令核对顶点、拓扑、材质索引、UV、内嵌图像、灯具和遮罩。将最后一个参数换成本次重建目录。

~~~powershell
blender -b --factory-startup -Y --python-exit-code 1 -P concept/check_hq.py -- Oracle-HQ tmp/oracle-hq-builds/HQ-xxxxxxxx
~~~

## English

Extract to a writable folder. Install Blender 5.1.1, place a portable copy at blender/blender.exe or set BLENDER_PATH. The full Windows archive includes SC5 Asset Editor 1.35.9. For a source checkout set SC5_PLUGIN_ROOT to the full editor folder containing ny_facade.

Open the extracted root folder in Codex and attach reference images. Ask Codex to build a complete OpenSCP building. The workflow covers sizing, geometry, native materials, windows, lot painting and automatically placed lights. Import the resulting native .blend into OpenSCP.

Use Oracle-HQ/Oracle-A.blend through Oracle-F.blend directly, or run ASSET-Oracle.cmd to rebuild all six. To rebuild one or more, run `.\ASSET-Agent.cmd hq EF`. Outputs are written to a fresh folder under tmp/oracle-hq-builds. The table lists building mesh triangles, lot dimensions, spots, line lights and point lights.
