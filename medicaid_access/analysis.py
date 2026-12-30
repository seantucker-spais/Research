"""Access analysis. Straight-line distance from each population point to provider sites."""
import numpy as np, pandas as pd
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
import rules

R = 3958.8  # earth radius, miles

def _xyz(df):
    la, lo = np.radians(df.lat.to_numpy(float)), np.radians(df.lon.to_numpy(float))
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]

def _chord(miles):
    return 2 * np.sin(np.asarray(miles) / R / 2)

def classify(df, wa_urban):
    cls = [rules.CA_CLASS_OF.get(c) if s == "CA" else ("Urban" if c in wa_urban else "Non-urban")
           for s, c in zip(df.state, df.county)]
    return df.assign(cls=cls)

def requirement(concern, state, cls, override=None):
    """(providers required, miles, drive minutes) or None when no numeric standard is loaded."""
    if override:
        return (1, override, None)
    rule = rules.CONCERNS[concern][state.lower()]
    return rule[cls] if rule else None

def evaluate(points, providers, concern, override=None):
    out = points.copy()
    req = [requirement(concern, s, c, override) for s, c in zip(out.state, out.cls)]
    out["need"] = [r[0] if r else np.nan for r in req]
    out["miles"] = [r[1] if r else np.nan for r in req]
    out["within"], out["nearest"] = 0, np.nan
    if len(providers) and len(out):
        tree, q = cKDTree(_xyz(providers)), _xyz(out)
        d, _ = tree.query(q)
        out["nearest"] = 2 * R * np.arcsin(np.clip(d / 2, 0, 1))
        has = out.miles.notna().to_numpy()
        if has.any():
            out.loc[has, "within"] = tree.query_ball_point(q[has], _chord(out.miles[has]), return_length=True)
    out["met"] = (out.within >= out.need).where(out.need.notna())
    return out

def by_county(res):
    r = res.dropna(subset=["met"]).copy()
    r["pop_met"] = r.population * r.met.astype(int)
    g = r.groupby(["state", "county", "cls"], as_index=False).agg(
        population=("population", "sum"), pop_met=("pop_met", "sum"), median_nearest_mi=("nearest", "median"))
    g["pct_met"] = (100 * g.pop_met / g.population).round(1)
    g["pop_gap"] = g.population - g.pop_met
    return g.drop(columns="pop_met").round({"median_nearest_mi": 1}).sort_values("pop_gap", ascending=False)

def suggest_sites(res, k=5):
    """Greedy pick of gap locations where one added site reaches the most under-served people."""
    gap = res[res.met == False].reset_index(drop=True)
    if gap.empty:
        return gap.assign(people_newly_met=[])
    xyz = _xyz(gap)
    reach = cKDTree(xyz).query_ball_point(xyz, _chord(gap.miles))  # who is in range of a site at each point
    sizes = np.array([len(r) for r in reach])
    member = np.repeat(np.arange(len(gap)), sizes)
    site = np.concatenate([np.asarray(r, int) for r in reach])
    cover = csr_matrix((np.ones(len(site)), (site, member)), shape=(len(gap), len(gap)))  # rows: sites
    short = np.array(gap.need - gap.within, float)
    pop, picks = np.array(gap.population, float), []
    for _ in range(k):
        gain = cover @ (pop * (short == 1) + 0.01 * pop * (short > 1))
        best = int(np.argmax(gain))
        if gain[best] <= 0:
            break
        hit = cover[best].indices
        met = pop[hit][short[hit] == 1].sum()
        short[hit] -= 1
        picks.append(dict(rank=len(picks) + 1, state=gap.state[best], county=gap.county[best],
                          lat=round(gap.lat[best], 4), lon=round(gap.lon[best], 4), people_newly_met=int(met)))
    return pd.DataFrame(picks)
