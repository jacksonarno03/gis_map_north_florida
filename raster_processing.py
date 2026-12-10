import rasterio
import numpy as np
from pyproj import Geod

from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from pathlib import Path
from rasterio.transform import Affine

CACHE_DIR = (
    Path(__file__).resolve().parent
    / "data"
    / "raster_cache"
)

CACHE_DIR.mkdir(
    parents=True,
    exist_ok=True
)

BASE_URL = (
    "https://storage.googleapis.com/"
    "earthenginepartners-hansen/"
    "GFC-2025-v1.13/"
)

TILES = [
    "Hansen_GFC-2025-v1.13_lossyear_40N_090W.tif",
    "Hansen_GFC-2025-v1.13_lossyear_30N_090W.tif"
]

STUDY_BOUNDS = (
    -82.70,
    29.90,
    -81.50,
    30.60
)


def download_loss_data():

    raster_data = []

    for tile in TILES:

        url = BASE_URL + tile

        print(f"Reading: {tile}")

        with rasterio.open(url) as source:

            west = max(STUDY_BOUNDS[0], source.bounds.left)
            south = max(STUDY_BOUNDS[1], source.bounds.bottom)
            east = min(STUDY_BOUNDS[2], source.bounds.right)
            north = min(STUDY_BOUNDS[3], source.bounds.top)

            if west >= east or south >= north:
                continue

            window = from_bounds(
                west,
                south,
                east,
                north,
                transform=source.transform
            )

            window = window.round_offsets().round_lengths()

            values = source.read(
                1,
                window=window
            )

            transform = source.window_transform(window)

            raster_data.append({
                "values": values,
                "transform": transform,
                "crs": source.crs
            })

            print("Raster shape:", values.shape)

    return raster_data

def load_loss_data():

    cache_file = CACHE_DIR / "north_florida_loss_v113.npz"

    if cache_file.exists():

        print("Loading cached satellite data...")

        raster_data = []

        with np.load(
            cache_file,
            allow_pickle=False
        ) as cached:

            count = int(cached["count"].item())

            for i in range(count):

                raster_data.append({
                    "values": cached[f"values_{i}"],

                    "transform": Affine(
                        *cached[f"transform_{i}"]
                    ),

                    "crs": rasterio.crs.CRS.from_string(
                        cached[f"crs_{i}"].item()
                    )
                })

        return raster_data

    raster_data = download_loss_data()

    cache_data = {
        "count": len(raster_data)
    }

    for i, raster in enumerate(raster_data):

        cache_data[f"values_{i}"] = raster["values"]

        cache_data[f"transform_{i}"] = np.array(
            tuple(raster["transform"])[:6]
        )

        cache_data[f"crs_{i}"] = str(
            raster["crs"]
        )

    np.savez_compressed(
        cache_file,
        **cache_data
    )

    print("Satellite data cached successfully.")

    return raster_data

def analyze_annual_loss(raster_data):

    counts = np.zeros(26, dtype=np.int64)

    for raster in raster_data:

        values = raster["values"]

        counts += np.bincount(
            values.ravel(),
            minlength=26
        )[:26]

    annual_loss = {
        year: int(counts[year - 2000])
        for year in range(2001, 2026)
    }

    return annual_loss

if __name__ == "__main__":

    raster_data = load_loss_data()

    annual_loss = analyze_annual_loss(raster_data)

    for year, pixels in annual_loss.items():

        print(f"{year}: {pixels:,} loss pixels")

def calculate_pixel_areas(raster):

    values = raster["values"]
    transform = raster["transform"]

    rows, columns = values.shape

    geod = Geod(ellps="WGS84")

    pixel_areas = np.zeros(rows)

    for row in range(rows):

        west, north = transform * (0, row)
        east, south = transform * (1, row + 1)

        area, perimeter = geod.polygon_area_perimeter(
            [west, east, east, west],
            [north, north, south, south]
        )

        pixel_areas[row] = abs(area)

    return pixel_areas

def create_forest_mask(raster, forest_data):

    forest_data = forest_data.to_crs(
        raster["crs"]
    )

    mask = geometry_mask(
        forest_data.geometry,
        out_shape=raster["values"].shape,
        transform=raster["transform"],
        invert=True
    )

    return mask

def calculate_annual_acreage(
    raster_data,
    forest_data=None
):

    annual_area = np.zeros(26)

    for raster in raster_data:

        values = raster["values"]

        pixel_areas = calculate_pixel_areas(raster)

        if forest_data is not None:

            mask = create_forest_mask(
                raster,
                forest_data
            )

        else:

            mask = np.ones(
                values.shape,
                dtype=bool
            )

        for row in range(values.shape[0]):

            row_values = values[row][mask[row]]

            counts = np.bincount(
                row_values,
                minlength=26
            )[:26]

            annual_area += counts * pixel_areas[row]

    return {
        year: round(
            annual_area[year - 2000] / 4046.8564224,
            2
        )
        for year in range(2001, 2026)
    }