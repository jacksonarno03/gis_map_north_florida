from map_engine import (
    create_map,
    add_base_layers,
    add_map_tools,
    add_study_area,
    add_forest_boundaries,
    add_statistics_panel,
    add_tree_loss_layers,
    add_loss_chart,
    add_loss_legend,
    save_map
)

from data_processing import (
    download_forest_data,
    load_forest_data,
    clip_to_study_area
)

from analysis import (
    calculate_area,
    summarize_data,
    export_annual_statistics,
    validate_results
)

from raster_processing import (
    load_loss_data,
    calculate_annual_acreage
)


def main():

    print("Starting environmental monitor...")

    # ----------------------------------------
    # 1. Vector data processing
    # ----------------------------------------

    file_path = download_forest_data()

    forest_data = load_forest_data(file_path)

    forest_data = clip_to_study_area(forest_data)

    if forest_data.empty:
        raise ValueError("No forest boundaries found.")

    forest_data = calculate_area(forest_data)

    summary = summarize_data(forest_data)

    # ----------------------------------------
    # 2. Raster data processing
    # ----------------------------------------

    raster_data = load_loss_data()

    regional_loss = calculate_annual_acreage(
        raster_data
    )

    forest_loss = calculate_annual_acreage(
        raster_data,
        forest_data
    )

    # ----------------------------------------
    # 3. Data validation
    # ----------------------------------------

    validate_results(
        regional_loss,
        forest_loss,
        summary
    )

    # ----------------------------------------
    # 4. Export analytical results
    # ----------------------------------------

    export_annual_statistics(
        regional_loss,
        forest_loss
    )

    # Display terminal statistics

    print("\nAnnual Tree Cover Loss:")

    for year in regional_loss:

        print(
            f"{year}: "
            f"Region: {regional_loss[year]:,.2f} acres | "
            f"Forest: {forest_loss[year]:,.2f} acres"
        )

    print("\nCumulative Tree Cover Loss:")

    print(
        f"Regional loss: "
        f"{sum(regional_loss.values()):,.2f} acres"
    )

    print(
        f"National Forest boundary loss: "
        f"{sum(forest_loss.values()):,.2f} acres"
    )

    # Map generation

    environmental_map = create_map()

    add_base_layers(environmental_map)

    add_map_tools(environmental_map)

    add_study_area(environmental_map)

    add_forest_boundaries(
        environmental_map,
        forest_data
    )

    add_tree_loss_layers(
        environmental_map,
        raster_data
    )

    # Dashboard and visualization

    add_statistics_panel(
        environmental_map,
        summary,
        regional_loss,
        forest_loss
    )

    add_loss_chart(
        environmental_map,
        regional_loss,
        forest_loss
    )

    add_loss_legend(environmental_map)

    # Export interactive map


    save_map(environmental_map)

    print("\nEnvironmental monitoring complete.")


if __name__ == "__main__":
    main()