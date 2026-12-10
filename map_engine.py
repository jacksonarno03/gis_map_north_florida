import folium
import numpy as np
import matplotlib.pyplot as plt
import io
import base64

from rasterio.transform import array_bounds
from folium.raster_layers import ImageOverlay
from folium.plugins import (
    Fullscreen,
    MiniMap,
    MousePosition,
    MeasureControl
)
from pathlib import Path
from branca.element import MacroElement, Template

def create_map():

    environmental_map = folium.Map(
        location=[30.25, -82.10],
        zoom_start=9,
        tiles=None,
        control_scale=True
    )

    return environmental_map

def add_base_layers(environmental_map):

    folium.TileLayer(
        tiles="OpenStreetMap",
        name="Street Map",
        show=False
    ).add_to(environmental_map)

    folium.TileLayer(
        tiles=(
            "https://server.arcgisonline.com/"
            "ArcGIS/rest/services/World_Imagery/"
            "MapServer/tile/{z}/{y}/{x}"
        ),
        attr="Esri World Imagery",
        name="Satellite Imagery",
        show=True
    ).add_to(environmental_map)

    return environmental_map

def add_map_tools(environmental_map):

    Fullscreen(
        position="topleft"
    ).add_to(environmental_map)

    MiniMap(
        toggle_display=True
    ).add_to(environmental_map)

    MousePosition(
        position="bottomleft",
        separator=" | ",
        prefix="Coordinates:",
        num_digits=5
    ).add_to(environmental_map)

    MeasureControl(
        position="topleft",
        primary_length_unit="meters",
        secondary_length_unit="kilometers",
        primary_area_unit="hectares",
        secondary_area_unit="acres"
    ).add_to(environmental_map)

    return environmental_map

def save_map(environmental_map):

    output_folder = Path(__file__).resolve().parent / "output"

    output_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = output_folder / "index.html"

    folium.LayerControl(
        collapsed=False
    ).add_to(environmental_map)

    environmental_map.save(str(output_file))

    print(f"Map successfully saved to: {output_file}")

def add_study_area(environmental_map):

    bounds = [
        [29.90, -82.70],
        [30.60, -81.50]
    ]

    folium.Rectangle(
        bounds=bounds,
        color="green",
        weight=2,
        fill=True,
        fill_opacity=0.05,
        tooltip="North Florida Study Area",
        popup="Environmental Change Monitoring Region"
    ).add_to(environmental_map)

    return environmental_map

def add_forest_boundaries(environmental_map, forest_data):

    folium.GeoJson(
        forest_data.to_json(),

        name="National Forest Boundaries",

        style_function=lambda feature: {
            "fillColor": "#228B22",
            "color": "#145214",
            "weight": 2,
            "fillOpacity": 0.25
        },

        highlight_function=lambda feature: {
            "weight": 4,
            "fillOpacity": 0.45
        },

        tooltip=folium.GeoJsonTooltip(
            fields=[
                "display_name",
                "acres",
                "hectares"
            ],
            aliases=[
                "Forest:",
                "Area (acres):",
                "Area (hectares):"
            ],
            localize=True
        ),

        popup=folium.GeoJsonPopup(
            fields=[
                "display_name",
                "acres",
                "hectares",
                "area_km2"
            ],
            aliases=[
                "Forest:",
                "Acres:",
                "Hectares:",
                "Square kilometers:"
            ],
            localize=True
        )

    ).add_to(environmental_map)

    return environmental_map

def add_statistics_panel(environmental_map, summary, regional_loss, forest_loss):

    total_regional_loss = sum(
        regional_loss.values()
    )

    total_forest_loss = sum(
        forest_loss.values()
    )

    peak_year = max(
        regional_loss,
        key=regional_loss.get
    )

    panel = f"""
    <div id="statistics-panel" style="
        position: absolute;
        bottom: 75px;
        left: 15px;
        width: 265px;
        min-width: 180px;
        max-width: 80%;
        min-height: 120px;
        max-height: 75%;
        background: white;
        color: #222;
        border: 1px solid #345c40;
        border-radius: 8px;
        padding: 14px;
        z-index: 9999;
        font-family: Arial;
        font-size: 13px;
        box-shadow: 0 2px 8px #0003;
        resize: both;
        overflow: auto;
    ">
    

        <h4 style="margin-top: 0;">
            North Florida Environmental Monitor
        </h4>

        <small>Satellite-derived analysis | 2001–2025</small>

        <hr>

        <b>National Forest boundary:</b><br>
        {summary['total_acres']:,.0f} acres

        <hr>

        <b>Regional tree cover loss:</b><br>
        {total_regional_loss:,.0f} acres

        <br><br>

        <b>Loss within National Forest boundary:</b><br>
        {total_forest_loss:,.0f} acres

        <br><br>

        <b>Peak regional loss year:</b> {peak_year}

        <br>

        <b>2025 regional loss:</b>
        {regional_loss[2025]:,.0f} acres

        <hr>

        <small>
            Sources: USDA Forest Service and
            Hansen Global Forest Change v1.13.<br><br>

            Tree cover loss does not necessarily
            indicate permanent deforestation.
        </small>

    </div>
    """

    environmental_map.get_root().html.add_child(
    folium.Element(panel)
    )

    attach_panel_to_map(
        environmental_map,
        "statistics-panel"
    )

    return environmental_map

def add_tree_loss_layers(
    environmental_map,
    raster_data
):

    periods = [
        (1, 5, [253, 224, 71]),
        (6, 10, [245, 158, 11]),
        (11, 15, [249, 115, 22]),
        (16, 20, [220, 38, 38]),
        (21, 25, [147, 51, 234])
    ]

    for start, end, color in periods:

        layer = folium.FeatureGroup(
            name=f"Tree Loss: {2000 + start}–{2000 + end}",
            show=(start == 21)
        )

        for raster in raster_data:

            values = raster["values"]

            mask = (
                (values >= start) &
                (values <= end)
            )

            rgba = np.zeros(
                (*values.shape, 4),
                dtype=np.uint8
            )

            rgba[mask, :3] = color
            rgba[mask, 3] = 220

            west, south, east, north = array_bounds(
                values.shape[0],
                values.shape[1],
                raster["transform"]
            )

            ImageOverlay(
                image=rgba,
                bounds=[
                    [south, west],
                    [north, east]
                ],
                opacity=0.8,
                mercator_project=True,
                interactive=False
            ).add_to(layer)

        layer.add_to(environmental_map)

    return environmental_map

def add_loss_chart(
    environmental_map,
    regional_loss,
    forest_loss
):

    years = list(regional_loss.keys())

    fig, ax = plt.subplots(figsize=(7, 3.5))

    ax.bar(
        years,
        list(regional_loss.values()),
        color="#64748b",
        label="Entire study region"
    )

    ax.bar(
        years,
        list(forest_loss.values()),
        color="#15803d",
        label="Within National Forest boundary"
    )

    ax.set_title("Annual Tree Cover Loss")
    ax.set_xlabel("Year")
    ax.set_ylabel("Acres")

    ax.legend(fontsize=8)

    ax.grid(
        axis="y",
        alpha=0.2
    )

    fig.tight_layout()

    buffer = io.BytesIO()

    fig.savefig(
        buffer,
        format="png",
        dpi=120
    )

    plt.close(fig)

    encoded_image = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    buffer.close()

    html = f"""
    <div style="width: 650px;">
        <img
            src="data:image/png;base64,{encoded_image}"
            style="width: 100%; height: auto;"
        >
    </div>
    """

    iframe = folium.IFrame(
        html=html,
        width=680,
        height=380
    )

    popup = folium.Popup(
        iframe,
        max_width=700
    )

    folium.Marker(
        location=[30.25, -82.10],
        tooltip="View historical tree cover loss",
        popup=popup,
        icon=folium.Icon(
            color="darkgreen",
            icon="stats"
        )
    ).add_to(environmental_map)

    return environmental_map

def add_loss_legend(environmental_map):

    periods = {
        "2001–2005": "#fde047",
        "2006–2010": "#f59e0b",
        "2011–2015": "#f97316",
        "2016–2020": "#dc2626",
        "2021–2025": "#9333ea"
    }

    legend_items = ""

    for period, color in periods.items():

        legend_items += f"""
        <div style="margin: 5px 0;">
            <span style="
                display: inline-block;
                background: {color};
                width: 14px;
                height: 14px;
                margin-right: 8px;
            "></span>
            {period}
        </div>
        """

    legend = f"""
    <div id="loss-legend" style="
        position: absolute;
        bottom: 190px;
        right: 15px;
        background: white;
        color: #222;
        padding: 12px;
        border: 1px solid #777;
        border-radius: 6px;
        z-index: 9999;
        font-family: Arial;
        font-size: 12px;
    ">

        <b>Tree Cover Loss</b>

        <hr>

        {legend_items}

        <hr>

        <small>
            Hansen Global Forest Change<br>
            v1.13 | 2001–2025<br>
            Approx. 30 m resolution
        </small>

    </div>
    """

    environmental_map.get_root().html.add_child(
        folium.Element(legend)
    )

    attach_panel_to_map(
        environmental_map,
        "loss-legend"
    )

    return environmental_map

def attach_panel_to_map(environmental_map, panel_id):

    map_name = environmental_map.get_name()

    script = MacroElement()

    script._template = Template("""
        {% macro script(this, kwargs) %}

        var panel = document.getElementById(
            "{{ this.panel_id }}"
        );

        var mapContainer = {{ this.map_name }}.getContainer();

        if (panel) {

            mapContainer.appendChild(panel);

            L.DomEvent.disableClickPropagation(panel);

            L.DomEvent.disableScrollPropagation(panel);
        }

        {% endmacro %}
    """)

    script.panel_id = panel_id
    script.map_name = map_name

    script.add_to(environmental_map)