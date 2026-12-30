"""Data module: counties, population points, providers. Upload > live > synthetic demo."""
import io, json, pathlib
import numpy as np, pandas as pd, requests
import rules

HERE = pathlib.Path(__file__).parent
STATES = {"WA": "53", "CA": "06"}
UA = {"User-Agent": "medicaid-access-map/0.1"}

def counties():
    return json.loads((HERE / "data" / "counties.geojson").read_text())

def _rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [np.array(p[0]) for p in polys]

def _inside(xy, ring):
    x, y = xy[:, 0], xy[:, 1]
    hit = np.zeros(len(x), bool)
    for (x1, y1), (x2, y2) in zip(ring, np.roll(ring, -1, axis=0)):
        if y1 != y2:
            hit ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return hit

def assign_county(df):
    """Add state and county to rows with lat/lon; rows outside WA and CA are dropped."""
    df = df.reset_index(drop=True)
    xy = df[["lon", "lat"]].to_numpy(float)
    state, county = np.full(len(df), None), np.full(len(df), None)
    for f in counties()["features"]:
        for ring in _rings(f["geometry"]):
            lo, hi = ring.min(0), ring.max(0)
            idx = np.where(((xy >= lo) & (xy <= hi)).all(1))[0]
            if len(idx):
                got = idx[_inside(xy[idx], ring)]
                state[got] = "WA" if f["properties"]["STATE"] == "53" else "CA"
                county[got] = f["properties"]["NAME"]
    return df.assign(state=state, county=county).dropna(subset=["state"]).reset_index(drop=True)

def read_csv(file, need):
    df = pd.read_csv(file)
    df.columns = [c.strip().lower() for c in df.columns]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing columns: {', '.join(missing)}")
    for c in ("lat", "lon", "population"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.dropna(subset=need)

def census_points():
    """2020 Census tract population centers (total residents, not Medicaid enrollees)."""
    out = []
    for fips in STATES.values():
        url = f"https://www2.census.gov/geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR{fips}.txt"
        r = requests.get(url, headers=UA, timeout=60); r.raise_for_status()
        d = pd.read_csv(io.StringIO(r.content.decode("utf-8-sig")))
        out.append(d.rename(columns={"POPULATION": "population", "LATITUDE": "lat", "LONGITUDE": "lon"})[["lat", "lon", "population"]])
    return assign_county(pd.concat(out))

def osm_providers(concern):
    """OpenStreetMap sites. Says nothing about Medicaid enrollment or open panels."""
    filters = rules.CONCERNS[concern]["osm"]
    body = "".join(f'nwr{f}(area.s);' for f in filters)
    rows = []
    for iso in ("US-WA", "US-CA"):
        q = f'[out:json][timeout:120];area["ISO3166-2"="{iso}"]->.s;({body});out center;'
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, headers=UA, timeout=150)
        r.raise_for_status()
        for e in r.json()["elements"]:
            pos = e.get("center", e)
            rows.append(dict(name=e.get("tags", {}).get("name", "Unnamed site"), lat=pos.get("lat"), lon=pos.get("lon")))
    if not rows:
        raise ValueError("OpenStreetMap returned no sites for this provider type.")
    return assign_county(pd.DataFrame(rows).dropna())

def _scatter(n, seed, spread):
    rng = np.random.default_rng(seed)
    hubs = np.array([  # lat, lon, weight
        [47.61,-122.33,10],[47.25,-122.44,4],[47.66,-117.43,3],[45.64,-122.66,2],[46.60,-120.51,1],[46.21,-119.14,1],[48.75,-122.48,1],
        [34.05,-118.24,30],[32.72,-117.16,10],[37.34,-121.89,8],[37.77,-122.42,8],[38.58,-121.49,6],[36.74,-119.79,4],[35.37,-119.02,3],
        [34.11,-117.29,7],[40.59,-122.39,1],[40.80,-124.16,1]])
    pick = rng.choice(len(hubs), n, p=hubs[:, 2] / hubs[:, 2].sum())
    pts = hubs[pick, :2] + rng.normal(0, spread, (n, 2))
    return pd.DataFrame(pts, columns=["lat", "lon"])

def demo_points():
    d = _scatter(5000, 1, 0.3)
    d["population"] = np.random.default_rng(2).integers(500, 6000, len(d))
    return assign_county(d)

def demo_providers(concern):
    i = list(rules.CONCERNS).index(concern)
    d = assign_county(_scatter(260 if i < 2 else 120, 10 + i, 0.2))
    return d.assign(name=[f"DEMO {rules.CONCERNS[concern]['provider']} {n+1}" for n in range(len(d))])
