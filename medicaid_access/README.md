# Medicaid access map (Washington and California)

A Streamlit prototype that compares provider locations with state Medicaid distance standards.

> **Status: prototype. Not for compliance use.** Default results use synthetic providers and members and say nothing about real access. Do not upload real enrollee data to a public deployment.

## Run

    pip install -r requirements.txt
    streamlit run app.py

## Data

Defaults are synthetic. You can upload providers (`name, lat, lon`; optional `provider_type`, `accepting`) and members (`lat, lon, population`). The live OpenStreetMap (ODbL) and 2020 Census options have not been tested.

County boundaries in `data/counties.geojson` are a Washington and California subset of the county file in [plotly/datasets](https://github.com/plotly/datasets) (MIT License, copyright Plotly Technologies Inc.).

## Limits

- Distance is straight-line, not drive or transit time.
- Washington urban status is approximated by county; the state contract designates it by ZIP code.
- Some categories have no numeric standard loaded and are not scored.
- Standards were checked on 2026-12-30. Sources are linked in the app and in `rules.py`.
