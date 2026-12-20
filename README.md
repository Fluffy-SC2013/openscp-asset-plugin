# OpenSCP Asset Plugin

**v0.1.0 · versionCode 1 · Windows · LOD1**

[简体中文](#简体中文) · [English](#english) · [Releases](https://github.com/Fluffy-SC2013/openscp-asset-plugin/releases) · [Release notes](docs/RELEASE.md)

## 简体中文

OpenSCP Asset Plugin 是面向 **SimCity（2013）建筑模组作者**的 Windows 建模工具。把建筑照片、立面图或平面图交给 Codex，它会根据参考图确定比例，调用 Blender 生成模型，并配置 SC5 原生材质、门窗、地块铺装和灯光。

你得到的是一份可编辑的 **`.blend` 建筑场景**。将它导入 OpenSCP 后，可以继续设置建筑属性、菜单和道路连接，最后构建游戏使用的 `.package`。

### 下载与安装

1. 在 [Releases](https://github.com/Fluffy-SC2013/openscp-asset-plugin/releases) 下载 **`OpenSCP-Asset-Plugin-v0.1.0-Windows.zip`**，完整解压到可写目录。请选择这个 Windows 附件，GitHub 自动生成的 Source code 压缩包不含 SC5 编辑器和材质库。
2. 安装 [Blender 5.1.1](https://download.blender.org/release/Blender5.1/)。也可以将便携版放到解压目录下，使可执行文件位于 `blender/blender.exe`。
3. 用 Codex 打开包含 `ASSET-Agent.cmd` 的整个文件夹。完整包自带 SC5 Asset Editor 1.35.9，建模脚本使用 Blender 自带的 Python。

### 用参考图制作第一栋建筑

上传参考图，指出要做的建筑。如果已知层数、游戏尺寸或入口方向，一并告诉 Codex。正面图有助于判断层高和开窗，侧面图或俯视图有助于确定进深。

> 按图中靠街的六层公寓制作 OpenSCP 建筑。保留入口雨棚和屋顶水塔，停车场放在楼后。完成后给我三视图和可导入的原生场景。

Codex 会结合游戏内同类建筑的尺寸样本补足缺失信息。检查正面、背面和俯视图后，可以继续要求局部修改，例如“保留楼体宽度，把入口移到左侧”。每次生成都会在 `tmp/studio/` 下创建新目录，方便比较版本。

### 哪个文件导入 OpenSCP？

| 文件 | 用途 |
| --- | --- |
| `native-*/building.blend` 或 `native-*/tower.blend` | **导入 OpenSCP**。包含楼体、原生材质、地块和灯光。 |
| `front.png`、`rear.png`、`top.png` | 检查建筑比例与轮廓。 |
| `blockout.blend` | 调整白模和检查几何。 |
| `recipe.json`、`scale.json` | 查看建模参数和定尺依据。 |
| `native-*/audit.json`、`native-*/surfaces.json` | 核对三角面预算、场地、灯光和逐面材质。 |

### 不用参考图也能试跑

在解压目录打开 PowerShell，运行随包公寓配方。第一条命令预览尺寸和层数，第二条生成原生场景。

~~~powershell
.\ASSET-Agent.cmd scale concept/apartment.json
.\ASSET-Agent.cmd model concept/apartment.json --native
~~~

当返回的 JSON 中 `ok` 为 `true` 时，在 `native.output` 目录打开 `native.file` 指定的文件。

### 可选的桌面工作室

如果想自己调整尺寸、层数、屋顶设备和停车场，安装带 Tk 的 Python，在解压目录运行以下命令。

~~~powershell
python -m pip install -r requirements.txt
.\ASSET-Studio.cmd
~~~

选择预设或载入配方，点击 **生成白模与三视图**，检查预览后点击 **导出原生版**。修改参数后请先重新生成预览。顶栏可切换简体中文和英语，工作室会保留输入并记住语言选择。工作室直接生成时使用表单参数，参考图由 Codex 判读。

### 环境与兼容性

- 找不到 Blender 时，将 `BLENDER_PATH` 设为 `blender.exe` 的完整路径。
- 从源码运行时，将 `SC5_PLUGIN_ROOT` 设为 SC5 Asset Editor 1.35.9 完整版目录，该目录下应有 `ny_facade/lot_paint.py`。
- 当前生成 LOD1。不同建筑类别的三角面上限见 [budgets.json](concept/budgets.json)。导入后请在 OpenSCP 核对地块朝向、入口和最终转换结果。

## English

OpenSCP Asset Plugin is a Windows tool for **SimCity (2013) building modders**. Give Codex photos, elevations, or floor plans. It estimates proportions, runs Blender to build the model, and adds native SC5 materials, doors, windows, lot surfaces, and lighting.

The result is an editable **`.blend` scene**. Import it into OpenSCP to configure building properties, menu placement, and street connections, then build a `.package` for the game.

### Download and install

1. Download **`OpenSCP-Asset-Plugin-v0.1.0-Windows.zip`** from [Releases](https://github.com/Fluffy-SC2013/openscp-asset-plugin/releases). Extract the entire archive to a writable folder. GitHub’s automatic Source code archives omit the SC5 editor and material library.
2. Install [Blender 5.1.1](https://download.blender.org/release/Blender5.1/). For a portable installation, place the executable at `blender/blender.exe` inside the extracted folder.
3. Open the folder containing `ASSET-Agent.cmd` in Codex. The Windows archive includes SC5 Asset Editor 1.35.9. The modeling scripts use Blender’s bundled Python.

### Build your first building from images

Attach your references and identify the building you want. Include any known floor count, game dimensions, or entrance orientation. A front view helps establish floor heights and window spacing. A side or overhead view helps establish depth.

> Model the six-story apartment building facing the street for OpenSCP. Keep the entrance canopy and rooftop water tank. Put the parking lot behind the building. Return three views and the native scene for import.

Codex uses measurements from comparable in-game buildings to estimate missing dimensions. Review the front, rear, and overhead views, then request specific changes such as “Keep the width and move the entrance to the left.” Each build creates a new folder under `tmp/studio/` so you can compare revisions.

### Which file should I import?

| File | Purpose |
| --- | --- |
| `native-*/building.blend` or `native-*/tower.blend` | **Import into OpenSCP**. Includes the building, native materials, lot, and lights. |
| `front.png`, `rear.png`, `top.png` | Review the proportions and silhouette. |
| `blockout.blend` | Inspect or edit the preliminary geometry. |
| `recipe.json`, `scale.json` | Review the modeling parameters and sizing decisions. |
| `native-*/audit.json`, `native-*/surfaces.json` | Check the triangle budget, lot, lights, and material assignments. |

### Try a build without reference images

Open PowerShell in the extracted folder. The first command reports the dimensions and floor count for the included apartment recipe. The second builds the native scene.

~~~powershell
.\ASSET-Agent.cmd scale concept/apartment.json
.\ASSET-Agent.cmd model concept/apartment.json --native
~~~

When the JSON response shows `ok` as `true`, open the file named by `native.file` in the `native.output` folder.

### Optional desktop studio

To adjust dimensions, floors, roof equipment, or parking by hand, install Python with Tk and run these commands in the extracted folder.

~~~powershell
python -m pip install -r requirements.txt
.\ASSET-Studio.cmd
~~~

Choose a preset or load a recipe. Select **Build model and three views**, review the preview, then select **Export native**. Rebuild the preview after changing parameters. The header lets you switch between English and Simplified Chinese without losing your inputs. Studio remembers your choice. Direct builds use the form values. Codex handles image interpretation.

### Configuration and compatibility

- If Blender cannot be found, set `BLENDER_PATH` to the full path to `blender.exe`.
- For a source checkout, set `SC5_PLUGIN_ROOT` to the full SC5 Asset Editor 1.35.9 folder containing `ny_facade/lot_paint.py`.
- This version generates LOD1. See [budgets.json](concept/budgets.json) for triangle limits by building category. After import, check the lot orientation, entrance, and converted model in OpenSCP.
