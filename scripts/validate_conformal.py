"""Y2 garantisinin SENTETIK veriyle dogrulanmasi (dagilim bilindigi icin risk olculebilir).

Dort senaryo, her biri 1.000 tekrar (kalibre et -> yeni veride riski olc):
  1. bagimsiz ornekler: konformal esik, sabit ve kalibrasyonda ayarlanmis esige karsi
  2. IYI/ORTA/ZAYIF gruplari: tek esik ile gruba kosullu (Mondrian) esik
  3. ayni ucusun benzer kareleri: kare duzeyi ile ucus duzeyi kalibrasyon
  4. dagilim kaymasi: garantinin BOZULDUGU durum

Bu sayilar yontemin ve kodun dogrulugunu gosterir; gercek ucus basarisi DEGILDIR.

Kullanim:
    py scripts/validate_conformal.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.reliability.conformal import MARGINAL, GroupThreshold, Threshold, calibrate, evaluate  # noqa: E402

ALPHA = 0.10
REPEATS = 1000
GRADES = np.array(["IYI", "ORTA", "ZAYIF"])
# Not kotulestikce ayni guven puaninda hata olasiligi artar (asiri ozguvenli model).
ERROR_SHIFT = {"IYI": -1.5, "ORTA": 0.0, "ZAYIF": 1.5}


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def draw(rng, n, shift):
    """Guven puani ve 'inilebilir' denirse hatali olma durumu."""
    scores = rng.uniform(0.0, 1.0, n)
    losses = rng.uniform(size=n) < sigmoid(2.0 - 5.0 * scores + shift)
    return scores, losses.astype(float)


def fixed(value):
    return Threshold(ALPHA, {MARGINAL: GroupThreshold(value, 0)})


def tuned(scores, losses):
    """Alisilmis yol: kalibrasyon verisinde ampirik riski alpha'yi asmayan en gevsek esik."""
    order = np.argsort(-scores)
    over = np.cumsum(losses[order]) / len(scores) > ALPHA
    return fixed(scores[order][np.argmax(over)] if over.any() else -np.inf)


def summary(values):
    v = np.asarray(values)
    return v.mean(), v.std(ddof=1) / np.sqrt(len(v)), (v > ALPHA).mean()


def scenario_iid(rng):
    out = {"Sabit esik 0,5": [], "Ayarlanmis esik (n=30)": [], "Konformal (n=30)": [], "Konformal (n=300)": []}
    abstain = {k: [] for k in out}
    for _ in range(REPEATS):
        s, etiket = draw(rng, 300, 0.0)
        ts, tl = draw(rng, 5000, 0.0)
        rules = (fixed(0.5), tuned(s[:30], etiket[:30]), calibrate(s[:30], etiket[:30], ALPHA), calibrate(s, etiket, ALPHA))
        for name, rule in zip(out, rules):
            report = evaluate(ts, tl, rule)
            out[name].append(report.risk)
            abstain[name].append(report.abstention_rate)
    return out, abstain


def scenario_groups(rng):
    out = {f"{m} - {g}": [] for m in ("Tek esik", "Mondrian") for g in GRADES}
    for _ in range(REPEATS):
        g = rng.choice(GRADES, size=400, p=[0.6, 0.25, 0.15])
        s, etiket = draw(rng, 400, np.array([ERROR_SHIFT[x] for x in g]))
        marginal, mondrian = calibrate(s, etiket, ALPHA), calibrate(s, etiket, ALPHA, groups=g)
        for grade in GRADES:
            ts, tl = draw(rng, 3000, ERROR_SHIFT[grade])
            out[f"Tek esik - {grade}"].append(evaluate(ts, tl, marginal).risk)
            out[f"Mondrian - {grade}"].append(evaluate(ts, tl, mondrian, groups=np.full(3000, grade)).risk)
    return out


def draw_flights(rng, flights, frames):
    """Ayni ucusun kareleri ortak zorluk ve birbirine cok yakin puan paylasir."""
    units = np.repeat(np.arange(flights), frames)
    base = np.repeat(rng.uniform(0.0, 1.0, flights), frames)
    wrong = np.repeat(rng.uniform(size=flights), frames) < sigmoid(2.0 - 5.0 * base)
    scores = np.clip(base + rng.normal(0, 0.01, len(units)), 0, 1)
    return scores, wrong.astype(float), units


def scenario_flights(rng):
    out = {"Kare duzeyi (n=600 sanilir)": [], "Ucus duzeyi (n=12)": []}
    for _ in range(REPEATS):
        s, etiket, u = draw_flights(rng, 12, 50)
        ts, tl, tu = draw_flights(rng, 500, 5)
        out["Kare duzeyi (n=600 sanilir)"].append(evaluate(ts, tl, calibrate(s, etiket, ALPHA), units=tu).risk)
        out["Ucus duzeyi (n=12)"].append(evaluate(ts, tl, calibrate(s, etiket, ALPHA, units=u), units=tu).risk)
    return out


def scenario_shift(rng):
    out = {"Kalibrasyonla ayni kosul": [], "Bozulmus kosul (or. sis)": []}
    for _ in range(REPEATS):
        rule = calibrate(*draw(rng, 300, 0.0), ALPHA)
        out["Kalibrasyonla ayni kosul"].append(evaluate(*draw(rng, 5000, 0.0), rule).risk)
        out["Bozulmus kosul (or. sis)"].append(evaluate(*draw(rng, 5000, 1.5), rule).risk)
    return out


def table(results, abstain=None):
    lines = ["| Yöntem | Ortalama risk | Standart hata | Ortalama ≤ α | Tek koşuda α'yı aşma |" + (" Çekinme |" if abstain else "")]
    lines.append("|---|---|---|---|---|" + ("---|" if abstain else ""))
    for name, values in results.items():
        mean, se, exceed = summary(values)
        verdict = "evet" if mean <= ALPHA + 2 * se else "**hayır**"
        row = f"| {name} | {mean:.4f} | {se:.4f} | {verdict} | %{100 * exceed:.0f} |"
        lines.append(row + (f" %{100 * np.mean(abstain[name]):.0f} |" if abstain else ""))
    return "\n".join(lines)


def plot(iid, flights, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    panels = (
        (axes[0], {k: iid[k] for k in ("Konformal (n=30)", "Konformal (n=300)")}, "Bağımsız örnekler"),
        (axes[1], flights, "Aynı uçuşun benzer kareleri"),
    )
    for ax, data, title in panels:
        for (name, values), color in zip(data.items(), ("#d95f02", "#1b6ca8")):
            ax.hist(values, bins=40, alpha=0.55, color=color, label=f"{name}, ort. {np.mean(values):.3f}")
        ax.axvline(ALPHA, color="black", linestyle="--", label=f"hedef α = {ALPHA}")
        ax.set(title=title, xlabel="gerçekleşen risk", ylabel="tekrar sayısı")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)


def main() -> None:
    rng = np.random.default_rng(42)
    iid, abstain = scenario_iid(rng)
    groups, flights, shift = scenario_groups(rng), scenario_flights(rng), scenario_shift(rng)
    print(f"alpha = {ALPHA}, tekrar = {REPEATS}, tohum = 42")
    for title, text in (
        ("1. Bagimsiz ornekler", table(iid, abstain)),
        ("2. Gruplar", table(groups)),
        ("3. Ucuslar", table(flights)),
        ("4. Dagilim kaymasi", table(shift)),
    ):
        print(f"\n### {title}\n{text}")
    try:
        plot(iid, flights, ROOT / "docs" / "konformal_dogrulama.png")
    except ModuleNotFoundError as exc:
        print(f"\nGrafik atlandi ({exc.name} kurulu degil, bkz. requirements.txt).")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
