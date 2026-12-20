# OpenSCP Asset Plugin · Oracle HQ | Windows 首发版 / First Windows Release

## 简体中文

把建筑参考图发给 Codex，就能在 Blender 中制作可导入 OpenSCP 的 SimCity 建筑。每栋建筑的模型、SC5 原生材质与窗户、地块铺装和灯光都保存在同一个 `.blend` 文件中。

**请下载 `OpenSCP-ASSET-Oracle-HQ-Windows.zip`。** GitHub 自动生成的 Source code 压缩包不含 SC5 Asset Editor 1.35.9、原生材质资源和 Oracle HQ 六栋原件。

### 从参考图开始

1. 安装 Blender 5.1.1，将完整包解压到可写目录。
2. 在 Codex 中打开包含 `ASSET-Agent.cmd` 的文件夹，上传参考图。可以直接说「按图制作这栋楼，交付 OpenSCP 原生版」。
3. Codex 会根据参考图和游戏样本确定尺寸，生成建筑、绘制地面，并根据入口、柱廊和立面凹口自动布光。将返回的原生 `.blend` 导入 OpenSCP。

### 复现 Oracle HQ

`Oracle-HQ` 目录包含 A–F 六栋原始工程、预览、逐面材质清单和灯位记录。双击 `ASSET-Oracle.cmd` 可重建整套园区。六栋均通过重建比对，几何、UV、内嵌贴图、地面遮罩及 **122 盏原生灯光**与原件一致。每栋 LOD1 楼体网格均在办公楼 4,000 三角面预算内。

可选的 **ASSET Studio** 支持简体中文和 English，切换时保留当前输入，并记住语言偏好。安装带 Tk 的 Python，运行 `python -m pip install -r requirements.txt`，再双击 `ASSET-Studio.cmd`。参考图建模和 Oracle HQ 重建可直接使用 Blender 自带的 Python。

---

## English

Give Codex architectural reference images to create SimCity buildings in Blender for import into OpenSCP. Each `.blend` contains the building, native SC5 materials and windows, a painted lot, and lighting.

**Download `OpenSCP-ASSET-Oracle-HQ-Windows.zip`.** GitHub’s automatic Source code archives omit SC5 Asset Editor 1.35.9, the native material library, and the six original Oracle HQ scenes.

### Start with a reference image

1. Install Blender 5.1.1 and extract the full archive to a writable folder.
2. Open the folder containing `ASSET-Agent.cmd` in Codex and attach your images. Try “Build this building from the references and deliver a native OpenSCP scene.”
3. Codex uses the images and in-game samples to size the building, generate the model, paint the lot, and place lights around entrances, colonnades, and recessed façades. Import the resulting native `.blend` into OpenSCP.

### Rebuild Oracle HQ

The `Oracle-HQ` folder includes the six original scenes (A–F), previews, per-face material assignments, and lighting records. Double-click `ASSET-Oracle.cmd` to rebuild the entire campus. All six rebuilds matched the originals in geometry, UVs, embedded textures, lot masks, and **122 native lights**. Each LOD1 building mesh stayed within the 4,000-triangle office budget.

The optional **ASSET Studio** interface supports English and Simplified Chinese. Switching languages preserves your inputs and saves your preference. Install Python with Tk, run `python -m pip install -r requirements.txt`, then launch `ASSET-Studio.cmd`. The Codex workflow and Oracle HQ rebuild can use Blender’s bundled Python.
