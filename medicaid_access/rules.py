"""Standards registry. Edit this file when a rule changes. Values checked 2026-12-30."""
FED_URL = "https://www.law.cornell.edu/cfr/text/42/438.68"
WA_URL = "https://www.hca.wa.gov/assets/billers-and-providers/imc-medicaid.pdf"
CA_URL = "https://www.blueshieldca.com/en/bsp/medi-cal-members/find-provider/alternative-access-providers"
CA_DENTAL_URL = "https://healthconsumer.org/wp/wp-content/uploads/2016/10/Network-Adequacy-in-Medi-Cal_NHelP_2024.pdf"

CA_CLASSES = {
 "Rural": "Alpine,Calaveras,Colusa,Del Norte,Glenn,Humboldt,Imperial,Inyo,Lassen,Mariposa,Mendocino,Modoc,Mono,Plumas,San Benito,Shasta,Sierra,Siskiyou,Tehama,Tuolumne,Trinity",
 "Small": "Amador,Butte,El Dorado,Fresno,Kern,Kings,Lake,Madera,Merced,Monterey,Napa,Nevada,San Bernardino,San Luis Obispo,Santa Barbara,Sutter,Tulare,Yolo,Yuba",
 "Medium": "Marin,Placer,Riverside,San Joaquin,Santa Cruz,Solano,Sonoma,Stanislaus,Ventura",
 "Dense": "Alameda,Contra Costa,Los Angeles,Orange,Sacramento,San Diego,San Francisco,San Mateo,Santa Clara",
}
CA_CLASS_OF = {c: k for k, v in CA_CLASSES.items() for c in v.split(",")}
# Assumption: HCA designates urban/non-urban by ZIP code. This county list is a stand-in.
WA_URBAN_DEFAULT = ["King", "Pierce", "Snohomish", "Clark", "Spokane", "Thurston", "Kitsap", "Benton", "Whatcom"]

# rule = {location class: (providers required, miles, drive minutes)}
def _wa(u, n): return {"Urban": (*u, 30), "Non-urban": (*n, 60)}
WA_2_10 = _wa((2, 10), (1, 25))
WA_1_25 = _wa((1, 25), (1, 25))
def _ca_flat(mi, mins=30): return {k: (1, mi, mins) for k in CA_CLASSES}
CA_TIER = {"Rural": (1, 60, 90), "Small": (1, 45, 75), "Medium": (1, 30, 60), "Dense": (1, 15, 30)}

# federal wait ceiling = business days (applies to contracts starting on/after 2027-07-09)
def _c(fed_cat, fed_wait, provider, wa, ca, wa_wait, ca_wait, osm, note=""):
    return dict(fed_cat=fed_cat, fed_wait=fed_wait, provider=provider, wa=wa, ca=ca,
                wa_wait=wa_wait, ca_wait=ca_wait, osm=osm, note=note)

WA_ROUTINE = "10 calendar days (routine symptomatic); 15 business days (preventive)"
def _spec(name, tag):
    return _c("Specialist", None, name, None, CA_TIER, "Not set in reviewed sources", "15 business days",
              [f'["healthcare:speciality"~"{tag}"]'],
              "Washington leaves high-volume specialist distances to each plan, subject to HCA approval.")

# medical concern -> Medicaid category and standards
CONCERNS = {
 "Routine or preventive care (adult)": _c("Primary care (adult)", 15, "Primary care provider", WA_2_10, _ca_flat(10), WA_ROUTINE, "10 business days", ['["amenity"~"^(doctors|clinic)$"]']),
 "Child well-visit or illness": _c("Primary care (pediatric)", 15, "Pediatric primary care", WA_2_10, _ca_flat(10), WA_ROUTINE, "10 business days", ['["healthcare:speciality"~"paediatrics"]']),
 "Pregnancy and prenatal care": _c("OB/GYN", 15, "OB/GYN (primary)", WA_2_10, _ca_flat(10), WA_ROUTINE, "10 business days", ['["healthcare:speciality"~"gyn|obstetric"]']),
 "Mental health (non-psychiatry)": _c("Mental health", 10, "Mental health professional", WA_1_25, CA_TIER, WA_ROUTINE, "10 business days", ['["healthcare"="psychotherapist"]']),
 "Psychiatric care": _c("Mental health / specialist", 10, "Psychiatrist", WA_1_25, CA_TIER, WA_ROUTINE, "15 business days", ['["healthcare:speciality"~"psychiatry"]']),
 "Substance use disorder": _c("Substance use disorder", 10, "SUD provider", WA_1_25, None, WA_ROUTINE, "County plan standard, not loaded", ['["healthcare:speciality"~"addiction"]'], "California SUD care runs under county plan standards, which are not loaded."),
 "Heart condition": _spec("Cardiologist", "cardiology"),
 "Cancer": _spec("Oncologist", "oncology"),
 "Diabetes or hormone condition": _spec("Endocrinologist", "endocrinology"),
 "Bone or joint problem": _spec("Orthopedic surgeon", "orthopaedics|orthopedics"),
 "Hospital care": _c("Hospital", None, "Hospital", WA_1_25, _ca_flat(15), "n/a", "n/a", ['["amenity"="hospital"]']),
 "Prescriptions": _c("Pharmacy", None, "Pharmacy", WA_2_10, _ca_flat(10), "n/a", "72-hour emergency supply", ['["amenity"="pharmacy"]']),
 "Child dental care": _c("Pediatric dental", None, "Pediatric dentist", None, _ca_flat(10), "Not loaded", "Not loaded", ['["amenity"="dentist"]'], "California dental distance comes from a 2024 NHeLP summary; verify it. Washington dental is outside the managed care contract used here."),
}
