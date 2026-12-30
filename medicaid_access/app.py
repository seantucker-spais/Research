import pandas as pd
import streamlit as st
import analysis, data, map_view, rules

st.set_page_config(page_title="Medicaid access map: WA and CA", layout="wide")
st.title("Medicaid access map: Washington and California")

census = st.cache_data(show_spinner="Loading Census tracts...", ttl=86400)(data.census_points)
osm = st.cache_data(show_spinner="Querying OpenStreetMap...", ttl=86400)(data.osm_providers)
demo_pts = st.cache_data(data.demo_points)
demo_prov = st.cache_data(data.demo_providers)

with st.sidebar:
    st.header("Selection")
    area = st.selectbox("State", ["Washington and California", "Washington", "California"])
    states = {"Washington": ["WA"], "California": ["CA"]}.get(area, ["WA", "CA"])
    concern = st.selectbox("Type of medical concern", list(rules.CONCERNS))
    c = rules.CONCERNS[concern]
    st.text_input("Medicaid category", c["fed_cat"], disabled=True)

    st.header("Data")
    psrc = st.radio("Providers", ["Demo (synthetic)", "Upload CSV (Medicaid network)", "OpenStreetMap (live)"])
    pfile = st.file_uploader("name, lat, lon; optional: provider_type, accepting (yes/no)", type="csv", key="p") if psrc.startswith("Upload") else None
    msrc = st.radio("Members", ["Demo (synthetic)", "Upload CSV (enrollees)", "Census 2020 tracts (all residents)"])
    mfile = st.file_uploader("lat, lon, population", type="csv", key="m") if msrc.startswith("Upload") else None

# --- data
try:
    if psrc.startswith("Upload"):
        if pfile is None:
            st.info("Upload a provider CSV to continue."); st.stop()
        providers = data.assign_county(data.read_csv(pfile, ["name", "lat", "lon"]))
        if "provider_type" in providers:
            types = sorted(providers.provider_type.dropna().unique())
            guess = [t for t in types if t.strip().lower() == c["provider"].lower()]
            chosen = st.sidebar.multiselect("Provider types in your file", types, guess, key=f"t-{concern}")
            providers = providers[providers.provider_type.isin(chosen)]
        else:
            st.sidebar.warning("No provider_type column: every row is treated as this provider type.")
        if "accepting" in providers and st.sidebar.checkbox("Only providers accepting new patients", True):
            providers = providers[providers.accepting.astype(str).str.lower().isin(["yes", "true", "1", "y"])]
    elif psrc.startswith("Open"):
        providers = osm(concern)
    else:
        providers = demo_prov(concern)
    if msrc.startswith("Upload"):
        if mfile is None:
            st.info("Upload a member CSV to continue."); st.stop()
        points = data.assign_county(data.read_csv(mfile, ["lat", "lon", "population"]))
    elif msrc.startswith("Census"):
        points = census()
    else:
        points = demo_pts()
except Exception as e:
    st.error(f"Data could not be loaded: {e}. Choose another source.")
    st.stop()

with st.sidebar:
    st.header("Provider")
    pool = providers[providers.state.isin(states)].reset_index(drop=True)
    labels = [f"{n} ({cty}, {s}) #{i+1}" for i, (n, cty, s) in enumerate(zip(pool["name"], pool.county, pool.state))]
    pick = st.selectbox(f"{c['provider']}", ["All providers of this type"] + labels)

    st.header("Modules")
    show_state = st.checkbox("State buffers", True)
    show_gap = st.checkbox("Members not meeting standard", True)
    show_met = st.checkbox("Members meeting standard", False)
    show_prov = st.checkbox("Provider sites", True)
    show_add = st.checkbox("Suggested new sites", True)
    plan = st.checkbox("Custom planning radius (not a Medicaid or state rule)", False)
    override = st.slider("Radius, miles", 1, 100, 25) if plan else None
    target = st.slider("Coverage target, % (your setting)", 50, 100, 90)
    wa_names = sorted(f["properties"]["NAME"] for f in data.counties()["features"] if f["properties"]["STATE"] == "53")
    wa_urban = st.multiselect("WA counties treated as urban (assumption)", wa_names, rules.WA_URBAN_DEFAULT)

# --- analysis
single = pick != "All providers of this type"
# members near a border may use providers in the other state, so test against all sites
sites = pool.iloc[[labels.index(pick)]] if single else providers
sites = analysis.classify(sites.reset_index(drop=True), wa_urban)
members = analysis.classify(points[points.state.isin(states)].reset_index(drop=True), wa_urban)
res = analysis.evaluate(members, sites, concern, override)
if single:
    res["need"] = res.need.where(res.need.isna(), 1)
    res["met"] = (res.within >= 1).where(res.need.notna())

# --- summary
def describe(s):
    if override:
        return f"**{s}:** 1 provider within {override} miles (custom planning radius)"
    rule = c[s.lower()]
    if not rule:
        return f"**{s}:** no numeric distance standard loaded, so not scored"
    seen = {}
    for k, v in rule.items():
        seen.setdefault(v, []).append(k)
    parts = [f"{'all areas' if len(k) == len(rule) else '/'.join(k)}: {v[0]} within {v[1]} mi" for v, k in seen.items()]
    wait = c[f"{s.lower()}_wait"]
    return f"**{s}:** " + "; ".join(parts) + f". State appointment standard: {wait}"

fed = (f"appointment wait of no more than {c['fed_wait']} business days (contracts from July 9, 2027)"
       if c["fed_wait"] else "no federal wait ceiling")
who = (f"the single site **{sites['name'].iloc[0]}** (the provider-count requirement is relaxed to 1)"
       if single else f"**{len(sites):,}** sites")
demo_used = [n for n, s in (("providers", psrc), ("members", msrc)) if s.startswith("Demo")]
lines = [
    f"Based on the Medicaid category **{c['fed_cat']}** ([42 CFR 438.68]({rules.FED_URL})), "
    f"for provider type **{c['provider']}** and case type **{concern}**, in **{area}**.",
    f"**Federal:** quantitative standard set by each state; {fed}.",
    *[describe(s) for s in states],
    f"**Selection is based on:** {who}; providers = {psrc}; members = {msrc}; coverage target {target}%.",
]
st.info("\n\n".join(lines))
if demo_used:
    st.warning(f"Synthetic {' and '.join(demo_used)}: the layout works, the numbers mean nothing about real access.")
if c["note"]:
    st.caption(c["note"])

scored = res.dropna(subset=["met"])
cols = st.columns(len(states) * 2)
for i, s in enumerate(states):
    x = scored[scored.state == s]
    if x.population.sum():
        pct = 100 * x.population[x.met.astype(bool)].sum() / x.population.sum()
        cols[2*i].metric(f"{s} meeting standard", f"{pct:.1f}%", f"{pct - target:+.1f} pts vs target")
        cols[2*i+1].metric(f"{s} people in gap", f"{x.population[~x.met.astype(bool)].sum():,.0f}")
    else:
        cols[2*i].metric(f"{s} meeting standard", "Not scored")

# --- map
new = analysis.suggest_sites(res)
layers = [map_view.county_layer(data.counties())]
if show_state:
    b = sites[sites.state.isin(states)].copy()
    req = [analysis.requirement(concern, s, k, override) for s, k in zip(b.state, b.cls)]
    b["radius_mi"] = [r[1] if r else 0 for r in req]
    for s, color in (("WA", [0, 120, 90]), ("CA", [40, 90, 200])):
        layers.append(map_view.buffer_layer(b[(b.state == s) & (b.radius_mi > 0)][["lat", "lon", "radius_mi"]], color, f"buf{s}"))

def dots(df, text):
    return df[["lat", "lon"]].assign(label=text)

if show_met:
    m = res[res.met == True]
    layers.append(map_view.point_layer(dots(m, m.county + " County: meets standard"), [120, 170, 120], 2, "met"))
if show_gap:
    g = res[res.met == False]
    layers.append(map_view.point_layer(dots(g, g.county + " County: does not meet"), [210, 50, 50], 3, "gap"))
if show_prov:
    layers.append(map_view.point_layer(dots(sites, sites["name"]), [20, 20, 20], 4, "prov"))
if show_add and len(new):
    layers.append(map_view.point_layer(dots(new, "Suggested site " + new["rank"].astype(str)), [255, 140, 0], 9, "new"))
st.pydeck_chart(map_view.deck(layers, states), height=620)
st.caption("Black: provider sites. Red: members not meeting the standard. Orange: suggested new sites. "
           "Circles: state distance around each site, sized by the site's county class. Scoring uses the member's county class.")

t1, t2, t3 = st.tabs(["Gaps by county", "Suggested sites", "Method and limits"])
with t1:
    table = analysis.by_county(res)
    st.dataframe(table, hide_index=True)
    st.download_button("Download CSV", table.to_csv(index=False), "county_gaps.csv")
with t2:
    st.dataframe(new, hide_index=True)
with t3:
    st.markdown(f"""
- Distance is straight-line, so it **overstates access** compared with road distance. Drive and transit times are not tested.
- Appointment waits are shown as standards only; they need secret shopper or scheduling data to test.
- California county classes follow the published list. Washington urban status is set by ZIP code in the contract; the county list here is a stand-in.
- OpenStreetMap and Census data say nothing about Medicaid enrollment. Use plan network and enrollee files for compliance work.
- Sources: [federal]({rules.FED_URL}), [Washington HCA contract]({rules.WA_URL}), [California standards]({rules.CA_URL}), [California dental]({rules.CA_DENTAL_URL}).
""")
