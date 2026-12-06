import json

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression

from voiceguard.ingest import parse_call
from voiceguard.ml.scorer import MODEL_PATH, SOFT_RULES, UnitVectorizer, agent_units, call_max
from voiceguard.policy import ROOT
from voiceguard.synth.generate import generate_calls

TARGET_RECALL = 0.98     # LOW: highest cut-off that still keeps this share of violations above it
MIN_PRECISION = 0.95     # HIGH: lowest cut-off whose flagged calls are at least this precise


def build(split, n, seed=0):
    units, owner, fam_u = [], [], []
    y_unit = {r: [] for r in SOFT_RULES}
    y_call = {r: [] for r in SOFT_RULES}
    for k, d in enumerate(generate_calls(split, n, seed)):
        u, idx = agent_units(parse_call(d))
        units.extend(u)
        owner.extend([k] * len(u))
        fam_u.extend([d["family"]] * len(u))
        for r in SOFT_RULES:
            bad = set(d["turn_labels"].get(r, []))
            y_unit[r].extend(1 if i in bad else 0 for i in idx)
            y_call[r].append(1 if r in d["labels"]["soft"] else 0)
    return {
        "units": units, "owner": np.array(owner), "fam_u": np.array(fam_u), "n": n,
        "y_unit": {r: np.array(v) for r, v in y_unit.items()},
        "y_call": {r: np.array(v) for r, v in y_call.items()},
    }


def pick_thresholds(p, y):
    if y.sum() == 0:
        return 0.2, 0.8
    low = 0.01
    for t in np.arange(0.01, 0.91, 0.01):
        if ((p > t) & (y == 1)).sum() / y.sum() >= TARGET_RECALL:
            low = float(t)
        else:
            break
    high = 0.99
    for t in np.arange(low + 0.05, 0.995, 0.01):
        sel = p >= t
        if sel.sum() >= 5 and y[sel].mean() >= MIN_PRECISION:
            high = float(t)
            break
    return round(low, 2), round(min(high, 0.99), 2)


def evaluate(p, y, low, high):
    flagged, caught = p >= high, p > low
    pos = int(y.sum())
    tp = int((flagged & (y == 1)).sum())
    fp = int((flagged & (y == 0)).sum())
    fn = int((~flagged & (y == 1)).sum())
    tn = int((~flagged & (y == 0)).sum())
    return {
        "precision_flag": tp / (tp + fp) if tp + fp else None,
        "recall_flag": tp / pos if pos else None,
        "recall_flag_or_band": int((caught & (y == 1)).sum()) / pos if pos else None,
        "false_positive_rate": fp / (fp + tn) if fp + tn else None,
        "band_fraction": float(((p > low) & (p < high)).mean()),
        "confusion_flag": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def new_lr():
    return LogisticRegression(C=4.0, class_weight="balanced", max_iter=2000)


def train(quiet=False, n_dev=5000, n_test=1500):
    say = (lambda *a: None) if quiet else print
    dev = build("dev", n_dev)
    test = build("test", n_test)

    vec = UnitVectorizer()
    Xd = vec.fit_transform(dev["units"])
    Xt = vec.transform(test["units"])
    say("turn-level units:", Xd.shape[0], "train,", Xt.shape[0], "test")

    models, thresholds, metrics, P_te = {}, {}, {}, {}
    for r in SOFT_RULES:
        yu = dev["y_unit"][r]
        oof = np.zeros(len(yu))
        for f in sorted(set(dev["fam_u"])):          # leave one template family out
            held = dev["fam_u"] == f
            m = new_lr().fit(Xd[~held], yu[~held])
            oof[held] = m.predict_proba(Xd[held])[:, 1]
        oof_call = call_max(oof, dev["owner"], dev["n"])
        thresholds[r] = pick_thresholds(oof_call, dev["y_call"][r])

        models[r] = new_lr().fit(Xd, yu)             # final model sees all 5 dev families
        P_te[r] = call_max(models[r].predict_proba(Xt)[:, 1], test["owner"], test["n"])
        metrics[r] = evaluate(P_te[r], test["y_call"][r], *thresholds[r])
        say(r, "LOW/HIGH", thresholds[r], json.dumps(metrics[r]))

    P = np.stack([P_te[r] for r in SOFT_RULES], axis=1)
    Y = np.stack([test["y_call"][r] for r in SOFT_RULES], axis=1)
    sens = []
    say("\nThreshold sensitivity on unseen test set (same LOW/HIGH for all rules):")
    say("LOW   HIGH  macro_recall(>LOW)  macro_precision(>=HIGH)  calls_in_band")
    for lo, hi in [(0.05, 0.95), (0.1, 0.9), (0.2, 0.8), (0.3, 0.7), (0.4, 0.6)]:
        rec = [((P[:, k] > lo) & (Y[:, k] == 1)).sum() / max(Y[:, k].sum(), 1) for k in range(4)]
        pre = [(Y[P[:, k] >= hi, k]).mean() if (P[:, k] >= hi).any() else 1.0 for k in range(4)]
        band = float(((P > lo) & (P < hi)).any(axis=1).mean())
        row = {"low": lo, "high": hi, "macro_recall": float(np.mean(rec)),
               "macro_precision": float(np.mean(pre)), "calls_in_band": band}
        sens.append(row)
        say(f"{lo:<5} {hi:<5} {row['macro_recall']:<19.3f} {row['macro_precision']:<24.3f} {band:.3f}")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"vec": vec, "models": models, "thresholds": thresholds}, MODEL_PATH, compress=3)
    out = ROOT / "reports" / "ml_metrics.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"thresholds": thresholds, "unseen_test": metrics, "sensitivity": sens,
                   "sizes": {"dev_calls": n_dev, "test_calls": n_test}}, f, indent=2)
    say("saved", MODEL_PATH, "and", out)
    return metrics


if __name__ == "__main__":
    train()
