"""定价公式（和项目说明第 3 节一致）。金额：円 = 日元，元 = 人民币。"""

from __future__ import annotations


def first_weight_jpy(weight_kg: float, p: dict) -> float:
    """首重：≤0.35kg 245 円，0.85kg 545 円，中间线性插值；更重时按 545 円封顶。"""
    fw = p["first_weight"]
    if weight_kg <= fw["low_kg"]:
        return float(fw["low_jpy"])
    if weight_kg >= fw["high_kg"]:
        return float(fw["high_jpy"])
    share = (weight_kg - fw["low_kg"]) / (fw["high_kg"] - fw["low_kg"])
    return fw["low_jpy"] + share * (fw["high_jpy"] - fw["low_jpy"])


def freight_cny(weight_kg: float, p: dict) -> float:
    return (first_weight_jpy(weight_kg, p) + p["per_kg_jpy"] * weight_kg) / p["fx"]


def net_income_cny(price_jpy: float, p: dict) -> float:
    return price_jpy * (1 - p["commission"]) / p["fx"]


def profit_cny(price_jpy: float, cost_cny: float, weight_kg: float, p: dict) -> float:
    return net_income_cny(price_jpy, p) - cost_cny - freight_cny(weight_kg, p)


def suggested_price_jpy(cost_cny: float, weight_kg: float, target_profit_cny: float, p: dict) -> float:
    return (cost_cny + freight_cny(weight_kg, p) + target_profit_cny) * p["fx"] / (1 - p["commission"])


def band_of(price_jpy: float, p: dict) -> dict | None:
    return next((b for b in p["bands"] if b["low"] <= price_jpy <= b["high"]), None)


def target_profit(price_jpy: float, p: dict) -> float:
    """这个售价要留多少毛利：主力档以上按毛利率下限（且不少于固定金额），以下按固定金额。"""
    band = band_of(price_jpy, p)
    if band and band.get("margin"):
        return max(p["target_profit_cny"], band["margin"] * net_income_cny(price_jpy, p))
    if band and band.get("profit_cny"):
        return band["profit_cny"]
    if price_jpy > max(b["high"] for b in p["bands"] if b["name"] == "主力"):
        return max(p["target_profit_cny"], p["margin_above_main"] * net_income_cny(price_jpy, p))
    return p["target_profit_cny"]


def cost_ceiling_cny(price_jpy: float, weight_kg: float, p: dict) -> float:
    """产品成本上限：超过它就留不够目标毛利。"""
    return net_income_cny(price_jpy, p) - freight_cny(weight_kg, p) - target_profit(price_jpy, p)


def round_down_80(price_jpy: float) -> int:
    """向下取到以 80 结尾的价位，例如 3,315 → 3,280。"""
    return int((price_jpy - 80) // 100 * 100 + 80)
