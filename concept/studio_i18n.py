"""Studio uses Simplified Chinese source messages and stable recipe IDs."""
import locale
import os
from pathlib import Path

LANGUAGES = {"zh-CN": "简体中文", "en": "English"}


def preference_path():
    return Path(os.getenv("APPDATA") or Path.home()) / "OpenSCP-ASSET" / "language.txt"


def language():
    try:
        saved = preference_path().read_text(encoding="utf8").strip()
        if saved in LANGUAGES:
            return saved
    except (OSError, UnicodeError):
        pass
    system = locale.getlocale()[0] or ""
    return "zh-CN" if system.lower().startswith(("zh", "chinese")) else "en"


def save_language(code):
    path = preference_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code, encoding="utf8")


EN = {
    "白模工作室": "Blockout Studio",
    "凹形公寓": "Courtyard",
    "矩形楼": "Box",
    "退台楼": "Stepped",
    "弧面办公楼": "Curved office",
    "自定义轮廓": "Custom",
    "普通建筑": "Standard",
    "低层建筑": "Low-rise",
    "办公楼": "Office",
    "地标": "Landmark",
    "特殊大型": "Oversized",
    "01   参考图与要求": "01   References and brief",
    "添加参考图": "Add images",
    "清空": "Clear",
    "02   建筑体量": "02   Massing",
    "开间总宽  m": "Width (m)",
    "进深  m": "Depth (m)",
    "楼层数": "Floors",
    "层高  m": "Floor height (m)",
    "旋转角度  °": "Rotation (°)",
    "建筑总高  m": "Total height (m)",
    "表现层数（含首层）": "Floors incl. ground",
    "03   组件与场地": "03   Components and site",
    "屋顶风机": "Roof fans",
    "管道": "Pipes",
    "水塔": "Water tank",
    "透贴消防梯": "Fire escape",
    "屋顶机房": "Plant room",
    "斜撑钢架": "Steel braces",
    "双排停车场": "Parking (2 rows)",
    "保存 Agent 任务": "Save Agent task",
    "载入配方": "Load recipe",
    "生成白模与三视图": "Build model and three views",
    "图片与文字供 Agent 读取，直接生成使用参数。": "The Agent reads your images and brief. Build uses the parameters above.",
    "3D 旋转": "Orbit",
    "正面": "Front",
    "背面": "Rear",
    "鸟瞰": "Top",
    "打开目录": "Folder",
    "导出原生版": "Export native",
    "透视投影": "Perspective",
    "重置视角": "Reset view",
    "原版尺度参考": "Scale samples",
    "自动定尺": "Auto scale",
    "选择预设开始，或载入已有配方": "Select a preset or load a recipe",
    "从参考比例推导游戏尺寸": "Calculate game dimensions",
    "住宅": "Residential",
    "商业": "Commercial",
    "工业": "Industrial",
    "参考比例   宽 / 深 / 总高（任意相同单位）": "Width / depth / total height in the same units",
    "例如 100 80 320。只套用样本时选择具体档位并留空。": "Example: 100 80 320. For sample dimensions, select a specific profile and leave blank.",
    "已套用 {}   ·   {} × {} × {} m   ·   {} 层，生成后更新预览": "{}   ·   {} × {} × {} m   ·   {} floors. Build to refresh the preview.",
    "定尺失败": "Scaling failed",
    "套用到配方": "Apply to recipe",
    "原版尺度参考  /  LOD1": "Game scale samples  /  LOD1",
    "推定档位": "Estimated profile",
    "数量": "Count",
    "中位宽 × 深 × 高 (m)": "Median W × D × H (m)",
    "代表模型 (m)": "Sample (m)",
    "住宅 · 低": "Residential · Low",
    "住宅 · 中": "Residential · Medium",
    "住宅 · 高": "Residential · High",
    "商业 · 低": "Commercial · Low",
    "商业 · 中": "Commercial · Medium",
    "商业 · 高": "Commercial · High",
    "商业 · 高层塔楼": "Commercial · Tower",
    "工业 · 小型": "Industrial · Small",
    "工业 · 大型": "Industrial · Large",
    "地标 · 铁塔": "Landmark · Eiffel",
    "地标 · 钟楼": "Landmark · Clock",
    "地标 · 城门": "Landmark · Gate",
    "Graphics 与 DLC0 抽样。宽深取网格外包，高从地面计，不含 Lot。密度按模板尺度推断。": "Graphics and DLC0 samples use mesh bounds and height above ground, excluding the lot. Density is estimated.",
    "缺图": "Missing",
    "{} 张": "Images: {}",
    "图片": "Images",
    "配方": "Recipes",
    "读取失败": "Load failed",
    "任务已保存，已复制给 Agent 的提示词     {}": "Task saved. Agent prompt copied     {}",
    "保存失败": "Save failed",
    "生成失败": "Build failed",
    "Blender 正在生成    {} / 3    ·    {}": "Blender rendering    {} / 3    ·    {}",
    "生成失败，请检查尺寸与面数预算": "Build failed. Check dimensions and triangle budget.",
    "{}{} / {} 三角面    ·    {} 个车位    ·    {} 处补光建议    ·    拖动旋转，滚轮缩放": "{}{} / {} triangles · Parking: {} · Suggested lights: {} · Drag to orbit, scroll to zoom",
    "选择可信的完整版 SC5 插件目录（包含 ny_facade）": "Choose a trusted full SC5 plugin folder containing ny_facade",
    "导出失败": "Export failed",
    "正在转换当前预览的原生材质、地块和照明…": "Converting preview materials, lot and lighting…",
    "原生导出失败": "Native export failed",
    "已重开核验    {} / {}": "Reopened and verified    {} / {}",
    "生成后可在这里旋转白模": "Build a model to orbit it here",
    "透视": "Perspective",
    "正交": "Orthographic",
    "请读取 {} 及同目录参考图，按 SCALES.md 的 Agent 自动定尺流程识别类型和主体比例，另存带 scale 的新配方。先用 python concept/studio.py --scale 核对，再生成白模。保留我明确指定的尺寸。":
        "Read {} and its reference images. Follow SCALES.md to identify the type and proportions of the target building. Save a new recipe with scale, check it with python concept/studio.py --scale, then build the blockout. Preserve my explicit dimensions.",
}
