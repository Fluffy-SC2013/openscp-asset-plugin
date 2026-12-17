"""Game-scale presets. Roof heights mirror quarter_tower.plant and its grille caps."""

def height_overhead(cfg):
    s=min(cfg["width"],cfg["depth"])
    roof=.199*s+.42 if "plant" in cfg["components"] else .82
    return cfg.get("tower",{}).get("lobby_m",10)+roof


def pitch_for(cfg):
    if cfg["shape"]=="quarter" and cfg.get("height_m") is not None:
        value=(cfg["height_m"]-height_overhead(cfg))/(cfg["floors"]-1+.86)
        if not 4<=value<=10:
            raise ValueError("总高与表现层数不匹配。请调整层数，使标准层高在 4–10 米。")
        return value
    return cfg["pitch"]


def tower_height(cfg):
    return height_overhead(cfg)+(cfg["floors"]-1+.86)*pitch_for(cfg)
