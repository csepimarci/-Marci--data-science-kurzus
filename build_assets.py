"""Builds the figures of final_presentation.md from results.json, test_predictions.csv and data/vehicles.csv.
Run from this folder after the notebook: python build_assets.py"""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = sys.argv[1] if len(sys.argv) > 1 else "results.json"
PRED = sys.argv[2] if len(sys.argv) > 2 else "test_predictions.csv"
OUT = "assets"; os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, MUTED, GRID, AXIS, SURF, GRAY = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb", "#b9b7b0"
plt.rcParams.update({
    "figure.dpi": 140, "savefig.dpi": 140, "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10.5, "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7,
    "axes.axisbelow": True, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.titlepad": 24, "lines.linewidth": 2, "legend.frameon": False, "legend.fontsize": 9.5,
    "xtick.major.size": 0, "ytick.major.size": 0})
usd = matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:,.0f}")


def subtitle(ax, s):
    ax.text(0, 1.015, s, transform=ax.transAxes, fontsize=9.5, color=INK2, va="bottom")


def save(fig, name):
    fig.savefig(f"{OUT}/{name}", bbox_inches="tight", pad_inches=0.25); plt.close(fig); print("saved", name)


R = json.load(open(RES))
P = pd.read_csv(PRED)

# ---- data figures (fuel kind as in the notebook)
df = pd.read_csv("data/vehicles.csv", low_memory=False)
df["kind"] = np.select([df.atvType.eq("EV"), df.atvType.eq("Plug-in Hybrid"), df.atvType.eq("Hybrid"),
                        df.fuelType1.eq("Diesel"), df.fuelType1.isin(["Natural Gas", "Hydrogen"])],
                       ["electric", "plug-in hybrid", "hybrid", "diesel", "other"], "gasoline")
df = df[(df.fuelCost08 > 0) & (df.year <= 2025)]
KINDS = [("gasoline", GRAY), ("diesel", ORANGE), ("hybrid", YELLOW), ("plug-in hybrid", AQUA), ("electric", BLUE)]

share = pd.crosstab(df.year, df.kind, normalize="index") * 100
s = share.loc[2000:2025]
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.axvspan(2023.5, 2025.5, color=GRID, alpha=0.6, lw=0)
ax.text(2024.5, 29, "locked\ntest", ha="center", va="top", fontsize=9, color=INK2)
for k, c, dy in [("electric", BLUE, 0), ("hybrid", YELLOW, 0), ("plug-in hybrid", AQUA, 1.2), ("diesel", ORANGE, -1.0)]:
    ax.plot(s.index, s[k], color=c, lw=2.4)
    ax.scatter([2025], [s.loc[2025, k]], s=36, color=c, edgecolor=SURF, zorder=3)
    ax.text(2025.9, s.loc[2025, k] + dy, f"{k}  {s.loc[2025, k]:.0f}%", va="center", fontsize=10, color=INK)
ax.set_xlim(2000, 2025.5); ax.set_ylim(0, 30); ax.set_ylabel("share of the year's models (%)")
ax.set_xticks(range(2000, 2026, 5))
ax.text(2000.4, 27, f"the rest is gasoline: {s.loc[2000, 'gasoline']:.0f}% in 2000, {s.loc[2025, 'gasoline']:.0f}% in 2025",
        fontsize=9.5, color=INK2)
ax.set_title("The electric wave hits exactly the test years")
subtitle(ax, "Share of each fuel kind among all car variants of a model year")
save(fig, "fp_mix.png")

fig, ax = plt.subplots(figsize=(9, 3.5))
for i, (k, c) in enumerate(KINDS[::-1]):
    v = df.loc[df.kind == k, "fuelCost08"]; cc = c if c != GRAY else MUTED
    ax.plot([v.quantile(.1), v.quantile(.9)], [i, i], color=cc, lw=2, alpha=0.5, solid_capstyle="round")
    ax.plot([v.quantile(.25), v.quantile(.75)], [i, i], color=cc, lw=7, solid_capstyle="butt")
    ax.scatter([v.median()], [i], s=60, color=SURF, edgecolor=INK, zorder=3)
    ax.text(v.quantile(.9) + 120, i, f"${v.median():,.0f}", va="center", fontsize=9.5)
ax.set_yticks(range(len(KINDS)), [k for k, _ in KINDS[::-1]]); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(usd); ax.set_xlim(0, 7000)
ax.set_xlabel("annual fuel cost (EPA: 15,000 miles a year, today's prices)")
ax.set_title("The target: what a car costs to drive for a year")
subtitle(ax, "Median (dot), middle 50% (thick bar), middle 80% (thin line)")
save(fig, "fp_cost.png")

# ---- leaks
lk = R["leak"]
fig, ax = plt.subplots(figsize=(8.5, 2.6))
vals = [("with the columns computed from consumption", lk["with_leaks"]["MAE"], lk["with_leaks"]["R2"], ORANGE),
        ("without them (spec sheet only)", lk["without"]["MAE"], lk["without"]["R2"], BLUE)]
for i, (lab, m, r2, c) in enumerate(vals):
    ax.barh(i, m, color=c, height=0.55)
    ax.text(m + 2, i, f"${m:,.0f} per car, R² = {r2:.3f}", va="center", fontsize=10)
ax.set_yticks(range(2), [v[0] for v in vals]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
ax.set_xlim(0, 190); ax.xaxis.set_major_formatter(usd); ax.set_xlabel("XGBoost, average error per car (walk-forward CV)")
ax.set_title("Columns that know the answer")
subtitle(ax, f"{len(lk['cols'])} columns (MPG, CO₂, barrels, savings…) are the target in another unit: dropped")
save(fig, "fp_leaks.png")

# ---- ladder
B = R["baselines"]
order = ["mean", "naive: median by fuel kind × class", "linear (log cost)", "decision tree", "XGBoost", "Random Forest"]
lab = {"mean": "mean", "naive: median by fuel kind × class": "naive: median by fuel kind × class",
       "linear (log cost)": "linear (log cost)", "decision tree": "decision tree", "XGBoost": "XGBoost",
       "Random Forest": "Random Forest"}
fig, ax = plt.subplots(figsize=(9, 3.6))
for i, k in enumerate(order):
    m, s = B[k]["MAE"], B[k]["MAE std"]
    ax.barh(i, m, xerr=s, color=BLUE if k in ("Random Forest", "XGBoost") else GRAY, height=0.55,
            error_kw=dict(ecolor=INK2, capsize=3, lw=1))
    ax.text(m + s + 12, i, f"${m:,.0f}", va="center", fontsize=10)
ax.set_yticks(range(len(order)), [lab[k] for k in order]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(usd); ax.set_xlim(0, 1050)
ax.set_xlabel("average error per car (MAE), mean ± std of 5 walk-forward folds (2019–2023)")
ax.set_title("Model ladder")
subtitle(ax, "Each fold predicts one model year from all earlier years")
save(fig, "fp_ladder.png")

# ---- seen vs new (the key diagnostic)
D = R["diag"]["by_seen"]
ms = [("naive: same car last year", MUTED), ("linear (log cost)", ORANGE), ("Random Forest", AQUA), ("XGBoost", BLUE)]
fig, ax = plt.subplots(figsize=(9.5, 3.9))
w = 0.2
for j, (m, c) in enumerate(ms):
    for i, part in enumerate(["seen", "new"]):
        v = D[m][part]; x = i + (j - 1.5) * w
        ax.bar(x, v, width=w * 0.92, color=c, label=m if i == 0 else None)
        ax.text(x, v + 8, f"${v:,.0f}", ha="center", fontsize=8.5)
ax.set_xticks([0, 1], [f"carry-over configurations ({R['diag']['seen_share']*100:.0f}% of cars)",
                       f"new configurations ({(1-R['diag']['seen_share'])*100:.0f}%)"])
ax.yaxis.set_major_formatter(usd); ax.set_ylabel("average error per car"); ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncol=2)
ax.set_title("Most cars are carry-overs, and there 'last year's cost' beats every model")
subtitle(ax, "Validation years 2019–2023; a configuration = make, model, engine, transmission, drive, fuel, class")
save(fig, "fp_seen_new.png")

# ---- feedback loop: paired differences
fb = R["feedback"]
items = [("XGBoost + last year's cost", fb["lag_xgb"]), ("Random Forest + last year's cost", fb["lag_rf"]),
         ("linear + last year's cost", fb["lag_lin"]), ("linear: + interactions on top", fb["inter_lin"]),
         ("rule (last year's cost, else RF) vs. RF + last year's cost", fb["rule_vs_rf_lag"])]
fig, ax = plt.subplots(figsize=(9.5, 3.4))
for i, (n, (m, s, k)) in enumerate(items):
    c = BLUE if (m + s) < 0 else GRAY
    ax.errorbar(m, i, xerr=s, fmt="o", color=c, capsize=3, markersize=8, markeredgecolor=SURF)
    ax.text(1.01, i, f"{m:+.1f} ± {s:.1f}  ({k}/5 better)", transform=ax.get_yaxis_transform(), va="center", fontsize=9)
ax.axvline(0, color=INK2, lw=1)
ax.set_yticks(range(len(items)), [n for n, _ in items]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(usd); ax.set_xlabel("change in average error per car (paired by fold; left = better)")
ax.set_title("Feedback loop: 'what did this car cost last year?'")
subtitle(ax, "Each change compared with the same model without it, on the same 5 folds")
save(fig, "fp_feedback.png")

# ---- final test
T = R["test"]["table"]
show = [("final: last year's cost, else Random Forest", "final model", BLUE), ("XGBoost", "XGBoost", GRAY),
        ("Random Forest", "Random Forest", GRAY), ("linear + last year's cost", "linear + last year's cost", GRAY),
        ("linear (log cost)", "linear (log cost)", GRAY), ("naive: same car last year", "naive: same car last year", GRAY),
        ("naive: median by fuel kind × class", "naive: median by kind × class", GRAY)]
fig, axs = plt.subplots(1, 2, figsize=(13, 4.2), gridspec_kw={"width_ratios": [1.35, 1]})
ax = axs[0]
for i, (k, n, c) in enumerate(show):
    m = T[k]["MAE"]; lo, hi = T[k]["ci"]
    ax.plot([lo, hi], [i, i], color=c if c != GRAY else MUTED, lw=3, alpha=0.6, solid_capstyle="round")
    ax.scatter([m], [i], s=70, color=c, edgecolor=SURF, linewidth=1.5, zorder=3)
    ax.text(hi + 10, i, f"${m:,.0f} [{lo:,.0f}; {hi:,.0f}]", va="center", fontsize=9.5, color=INK if i == 0 else INK2)
ax.set_yticks(range(len(show)), [n for _, n, _ in show]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(usd); ax.set_xlim(0, max(T[k]["ci"][1] for k, _, _ in show) * 1.45)
ax.set_xlabel("average error per car on 2024–2025, 95% bootstrap interval (resampling car models)")
ax.set_title("The test set, once: model years 2024–2025")
subtitle(ax, f"{R['test']['n']:,} cars; 2025 predicted by a model retrained with 2024")
ax = axs[1]
S = R["test"]["subsets"]
parts = [("carry-over", "carry-over"), ("new", "new configs"), ("electric", "electric")]
mods = [("final: last year's cost, else Random Forest", "final", BLUE), ("XGBoost", "XGBoost", AQUA),
        ("linear (log cost)", "linear", ORANGE)]
w = 0.26
for j, (k, n, c) in enumerate(mods):
    for i, (p, pn) in enumerate(parts):
        v = S[p][k]; x = i + (j - 1) * w
        ax.bar(x, v, width=w * 0.92, color=c, label=n if i == 0 else None)
        ax.text(x, v + 6, f"{v:,.0f}", ha="center", fontsize=8)
ax.set_xticks(range(3), [f"{pn}\n(n = {S[p]['n']:,})" for p, pn in parts])
ax.yaxis.set_major_formatter(usd); ax.grid(axis="x", visible=False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
ax.set_title("Where the errors are", fontsize=12)
subtitle(ax, "Average error per car on the test, by group")
save(fig, "fp_test.png")
