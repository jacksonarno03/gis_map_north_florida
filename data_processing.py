import requests
import geopandas as gpd
import json

from pathlib import Path
from shapely.geometry import box

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

FOREST_URL = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_ForestSystemBoundaries_01/MapServer/0/query"

def download_forest_data():
    output_file = DATA_DIR / "forest_boundaries.geojson"

    if output_file.exists():
        print("Forest data already downloaded.")
        return output_file

    params = {
        "where": "1=1",
        "geometry": "-82.70,29.90,-81.50,30.60",
        "geometryType": "esriGeometryEnvelope",
        "spatialRel": "esriSpatialRelIntersects",
        "inSR": 4326,
        "outSR": 4326,
        "outFields": "forestname",
        "returnGeometry": "true",
        "f": "geojson"
    }

    response = requests.get(
        FOREST_URL,
        params=params,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise RuntimeError(data["error"])

    if not data.get("features"):
        raise ValueError("No forest boundaries returned.")

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(data, file)

    print("Forest data downloaded successfully.")

    return output_file

def load_forest_data(file_path):

    forest_data = gpd.read_file(file_path)

    forest_data.columns = forest_data.columns.str.lower()

    forest_data = forest_data.to_crs("EPSG:4326")

    forest_data["geometry"] = (
        forest_data.geometry.make_valid()
    )

    print(f"Loaded {len(forest_data)} geographic features.")

    return forest_data


def clip_to_study_area(forest_data):

    study_area = box(
        -82.70,
        29.90,
        -81.50,
        30.60
    )

    clipped_data = gpd.clip(
        forest_data,
        study_area
    )

    clipped_data = clipped_data[
        ~clipped_data.geometry.is_empty
    ].copy()

    clipped_data = clipped_data[
        clipped_data.geometry.geom_type.isin(
            ["Polygon", "MultiPolygon"]
        )
    ].copy()

    clipped_data = clipped_data.dissolve(
        by="forestname",
        as_index=False
    )

    clipped_data["display_name"] = "Osceola National Forest"
    
    return clipped_data

