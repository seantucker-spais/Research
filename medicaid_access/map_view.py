"""Map layers. Each function returns one independent layer."""
import pydeck as pdk

MI = 1609.34

def county_layer(geo):
    return pdk.Layer("GeoJsonLayer", geo, stroked=True, filled=False, get_line_color=[110, 110, 110, 120], line_width_min_pixels=1)

def buffer_layer(df, color, lid):
    return pdk.Layer("ScatterplotLayer", df.assign(r=df.radius_mi * MI), id=lid, get_position=["lon", "lat"], get_radius="r",
                     stroked=True, filled=True, get_fill_color=color + [22], get_line_color=color + [150], line_width_min_pixels=1)

def point_layer(df, color, px, lid):
    return pdk.Layer("ScatterplotLayer", df, id=lid, get_position=["lon", "lat"], get_fill_color=color,
                     radius_min_pixels=px, radius_max_pixels=px, pickable=True)

def deck(layers, states):
    view = {("CA",): (37.2, -119.5, 5.0), ("WA",): (47.4, -120.5, 6.0)}.get(tuple(states), (41.0, -120.5, 4.1))
    return pdk.Deck(layers=layers, map_style=None, tooltip={"text": "{label}"},
                    initial_view_state=pdk.ViewState(latitude=view[0], longitude=view[1], zoom=view[2]))
