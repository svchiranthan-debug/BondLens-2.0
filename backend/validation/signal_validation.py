"""
Signal validation: does the model actually find mispricings?

The synthetic universe plants known mispricings in a minority of bonds and keeps their
sizes OUTSIDE the bond records (data.universe.PLANTED_MISPRICINGS), so the valuation
model never sees the answer. Here we compare the model's cheap/rich flags with that
hidden ground truth and report precision, recall and a confusion matrix.

This is the honest version of a "backtest" for a synthetic dataset: it measures whether
the method can recover a signal we know is there, not a trading track record.
"""

from typing import Dict, Any, List
from data.universe import PLANTED_MISPRICINGS


def _flag(z: float, threshold: float) -> str:
    if z >= threshold:
        return "cheap"
    if z <= -threshold:
        return "rich"
    return "none"


def evaluate_signal(enriched_bonds: List[Dict[str, Any]], threshold: float = 1.65) -> Dict[str, Any]:
    truth = {isin: ("cheap" if v > 0 else "rich") for isin, v in PLANTED_MISPRICINGS.items()}

    tp = fp = fn = tn = 0
    wrong_direction = 0
    rows = []
    for b in enriched_bonds:
        pred = _flag(b["z_score"], threshold)
        actual = truth.get(b["isin"], "none")
        if actual == "none" and pred == "none":
            tn += 1
        elif actual == "none":
            fp += 1
        elif pred == "none":
            fn += 1
        elif pred == actual:
            tp += 1
        else:
            wrong_direction += 1
            fp += 1
            fn += 1
        if actual != "none" or pred != "none":
            rows.append({
                "isin": b["isin"],
                "issuer": b["issuer"],
                "rating": b["rating"],
                "maturity_years": b["maturity_years"],
                "planted_bps": PLANTED_MISPRICINGS.get(b["isin"], 0.0),
                "model_gap_bps": b["relative_value_gap_bps"],
                "z_score": b["z_score"],
                "model_flag": pred,
                "planted": actual,
                "outcome": ("hit" if (pred == actual and actual != "none") else
                            "false alarm" if actual == "none" else
                            "missed" if pred == "none" else "wrong direction"),
            })

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    # Precision / recall at several thresholds, so the trade-off is visible
    curve = []
    for t in [0.65, 1.0, 1.25, 1.5, 1.65, 2.0, 2.5]:
        if t == threshold:
            curve.append({"threshold": t, "precision": round(precision, 3), "recall": round(recall, 3)})
            continue
        sub = evaluate_signal_counts(enriched_bonds, truth, t)
        curve.append({"threshold": t, **sub})

    rows.sort(key=lambda r: (r["outcome"] != "hit", -abs(r["planted_bps"])))
    return {
        "method": "Planted-mispricing recovery test on the synthetic universe",
        "threshold_z": threshold,
        "universe_size": len(enriched_bonds),
        "planted_count": len(truth),
        "flagged_count": sum(1 for b in enriched_bonds if _flag(b["z_score"], threshold) != "none"),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "wrong_direction": wrong_direction,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "threshold_curve": curve,
        "rows": rows,
        "caveat": "Measures whether the model recovers mispricings that were deliberately planted in synthetic data. It is not evidence of real-market trading performance.",
    }


def evaluate_signal_counts(enriched_bonds, truth, t):
    tp = fp = fn = 0
    for b in enriched_bonds:
        pred = _flag(b["z_score"], t)
        actual = truth.get(b["isin"], "none")
        if pred != "none" and pred == actual:
            tp += 1
        else:
            if pred != "none":
                fp += 1
            if actual != "none":
                fn += 1
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3)}
