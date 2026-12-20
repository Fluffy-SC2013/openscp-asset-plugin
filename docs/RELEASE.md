# OpenSCP Asset Plugin v0.1.0

**Windows · LOD1 · versionCode 1**

## 简体中文

首个公开版本面向 SimCity（2013）建筑模组作者。把照片、立面图或平面图交给 Codex，即可制作包含建筑、地块和灯光的 Blender 场景，再导入 OpenSCP 构建游戏模组。

### 本版功能

- **参考图建模**　根据建筑轮廓和游戏尺寸样本推算宽度、进深和层高，生成正面、背面和俯视图，便于逐轮修改。
- **SC5 原生材质与场地**　为墙面、屋顶和门窗分配原生材质，绘制地面与停车区域，并根据入口、柱廊和凹口布置灯光。
- **导出检查**　重开场景，检查建筑与地块的绑定、灯位和材质，按建筑类别核对 LOD1 三角面预算。
- **双语工作室**　可在简体中文和英语之间切换，保留当前输入，并记住语言选择。

### 开始使用

下载 **`OpenSCP-Asset-Plugin-v0.1.0-Windows.zip`**，完整解压并安装 Blender 5.1.1。在 Codex 中打开包含 `ASSET-Agent.cmd` 的文件夹，上传参考图，说明要制作哪栋建筑。将生成的 `building.blend` 或 `tower.blend` 导入 OpenSCP。

Windows 完整包包含 SC5 Asset Editor 1.35.9 和原生材质库。GitHub 自动生成的 Source code 压缩包需要另行配置这两项。首次使用可按包内 `README.md` 运行公寓配方，验证本地环境。

---

## English

This first release helps SimCity (2013) modders turn photos, elevations, or floor plans into editable Blender scenes. Use Codex to create the building, lot, and lighting, then import the scene into OpenSCP to build a game mod.

### What’s included

- **Modeling from reference images** — Estimate width, depth, and floor height from the building outline and in-game samples. Review front, rear, and overhead views as you refine the design.
- **Native SC5 materials and lots** — Assign materials to walls, roofs, doors, and windows. Paint ground and parking areas, then place lights based on entrances, colonnades, and recesses.
- **Export checks** — Reopen the scene to verify lot bindings, lights, and materials. Check the LOD1 triangle budget for the building category.
- **Bilingual Studio** — Switch between English and Simplified Chinese without losing your inputs. Studio remembers your language preference.

### Get started

Download **`OpenSCP-Asset-Plugin-v0.1.0-Windows.zip`**, extract the entire archive, and install Blender 5.1.1. Open the folder containing `ASSET-Agent.cmd` in Codex, attach your references, and identify the building you want. Import the resulting `building.blend` or `tower.blend` into OpenSCP.

The Windows archive includes SC5 Asset Editor 1.35.9 and its native material library. GitHub’s automatic Source code archives require separate setup for both. To check your installation, follow the apartment recipe walkthrough in `README.md`.
