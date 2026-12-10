import csv
import math

from pathlib import Path

def export_annual_statistics(
    regional_loss,
    forest_loss
):

    output_dir = (
        Path(__file__).resolve().parent
        / "output"
    )

    output_dir.mkdir(exist_ok=True)

    output_file = (
        output_dir / "annual_tree_cover_loss.csv"
    )

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "year",
            "regional_loss_acres",
            "national_forest_loss_acres",
            "outside_forest_loss_acres",
            "forest_share_percent"
        ])

        for year in regional_loss:

            region = regional_loss[year]

            forest = forest_loss[year]

            outside = region - forest

            percentage = (
                forest / region * 100
                if region > 0
                else 0
            )

            writer.writerow([
                year,
                region,
                forest,
                round(outside, 2),
                round(percentage, 2)
            ])

    print(f"Statistics exported to: {output_file}")

def calculate_area(forest_data):

    projected_data = forest_data.to_crs("EPSG:5070")

    square_meters = projected_data.geometry.area

    forest_data = forest_data.copy()

    forest_data["area_m2"] = square_meters

    forest_data["hectares"] = (
        square_meters / 10000
    ).round(2)

    forest_data["acres"] = (
        square_meters / 4046.8564224
    ).round(2)

    forest_data["area_km2"] = (
        square_meters / 1000000
    ).round(2)

    return forest_data


def summarize_data(forest_data):

    total_m2 = forest_data.to_crs(
        "EPSG:5070"
    ).geometry.union_all().area

    summary = {
        "forest_count": len(forest_data),
        "total_acres": round(total_m2 / 4046.8564224, 2),
        "total_hectares": round(total_m2 / 10000, 2),
        "total_km2": round(total_m2 / 1000000, 2)
    }

    return summary

def validate_results(
    regional_loss,
    forest_loss,
    summary
):

    expected_years = set(range(2001, 2026))

    if set(regional_loss) != expected_years:
        raise ValueError("Missing regional years.")

    if set(forest_loss) != expected_years:
        raise ValueError("Missing forest years.")

    for year in regional_loss:

        region = regional_loss[year]
        forest = forest_loss[year]

        if not math.isfinite(region) or not math.isfinite(forest):
            raise ValueError(f"Invalid value in {year}")

        if region < 0 or forest < 0:
            raise ValueError(f"Negative acreage in {year}")

        if forest > region:
            raise ValueError(
                f"Forest loss exceeds regional loss in {year}"
            )

    if sum(forest_loss.values()) > summary["total_acres"]:
        raise ValueError(
            "Cumulative loss exceeds boundary area."
        )

    print("All validation checks passed.")

    return True