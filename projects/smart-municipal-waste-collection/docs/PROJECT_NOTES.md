# Project Notes

## Data assumptions

The current checkout was inspected and did not include the optional external workbook or GIS CSV inputs. In that case, the main application falls back to embedded reference data for eight collection zones, truck types, directed road distances, and coordinates around Alexandria.

The fallback demand-history dataframe is empty. The demand prediction stage still runs from embedded ANN parameters, but historical train/test comparison is skipped. Do not interpret this as a model trained live from current city data.

## Model boundaries

- The ANN performs inference with embedded parameters; it is not retrained by the application at runtime.
- GA handles area-to-truck assignment.
- ACO handles the visit order for the areas assigned to each truck.
- Road distances are precomputed inputs and are asymmetric to represent direction-dependent road travel.
- There is no live traffic, GPS tracking, IoT ingestion, or live OSM fetching in this implementation.
- The current simplified routing model optimizes one route per truck and repeats the distance for its required trips rather than solving each trip as a separate routing problem.

## Validation and evaluation

The code validates distance matrices, assigned areas, route structure, and relevant input parameters. It compares ACO with a Nearest Neighbor baseline and uses brute force to calculate exact solutions for small instances (up to eight areas). A fixed random seed supports reproducible experiments.

## Suggested next improvements

1. Add a small public sample input dataset with clear provenance and licensing.
2. Add unit tests for matrix validation, route validity, ACO edge cases, and GA feasibility.
3. Separate the monolithic script into data, prediction, assignment, routing, dashboard, and CLI modules.
4. Add CI to run tests and a lightweight smoke test.
5. Add a benchmark report with actual outputs and a description of the evaluation setup.
