"""
Smart Municipal Waste Collection System — Unified End-to-End Pipeline 
================================================================================
Usage:
  CLI Full Pipeline & Benchmarks : python main.py
  CLI Specific Day Type          : python main.py --day-type Weekend --trials 30 --seed 42
  Interactive Web Dashboard      : streamlit run main.py
"""

from __future__ import annotations

import argparse
import math
import os
import random
import time
import warnings
from itertools import permutations
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=UserWarning)

# Optional dependencies handled gracefully so the single file runs in any environment
try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None

try:
    import joblib
except ImportError:  # pragma: no cover
    joblib = None

try:
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import train_test_split
except ImportError:  # pragma: no cover
    LinearRegression = None
    train_test_split = None

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover
    plt = None


# ==============================================================================
# SECTION 1: SHARED CONTRACTS, OPERATING ASSUMPTIONS & INPUT VALIDATION 
# ==============================================================================

VALID_AREA_IDS = {"A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"}
VALID_DAY_TYPES = {"Weekday", "Weekend"}

# Operational assumptions matching Person 1's Operations Assumptions sheet
AVG_TRUCK_SPEED_KMH = 25.0          # Average urban compactor speed in Ibrahimia/Alexandria (km/h)
TRANSFER_UNLOAD_MINUTES = 15.0      # Turnaround / weighbridge / unloading time per trip at Moharam Bek (min)
SHIFT_HOURS_PER_DAY = 8.0           # Standard daily operational shift duration (hours)

_DEPOT_ALIASES = (
    "transfer",
    "transfer_station",
    "moharam_bek",
    "moharam bek",
    "moharam bek transfer station",
    "depot",
    "ts",
)

_ORIGIN_NAMES = {"origin", "origin_id", "from", "source", "node"}
_DEST_NAMES = {"destination", "destination_id", "to", "target"}
_DIST_NAMES = {"distance", "distance_km", "km", "length_km", "road_km"}


def validate_input(population: float, area_km2: float, day_type: str, area_id: str) -> None:
    """Validate inputs for ANN waste demand prediction (Person 3 & Person 6 contract)."""
    if area_id not in VALID_AREA_IDS:
        raise ValueError(f"area_id must be one of {sorted(VALID_AREA_IDS)}, got {area_id!r}.")
    if day_type not in VALID_DAY_TYPES:
        raise ValueError(f"day_type must be 'Weekday' or 'Weekend', got {day_type!r}.")
    if population is None or float(population) <= 0:
        raise ValueError("population must be greater than zero.")
    if area_km2 is None or float(area_km2) <= 0:
        raise ValueError("area_km2 must be greater than zero.")


def resolve_depot(labels: Sequence[str] | pd.Index) -> str:
    """Return the depot node ID stored in the road-distance matrix."""
    cleaned = [str(label).strip() for label in labels]
    by_key = {label.casefold(): label for label in cleaned}
    for alias in _DEPOT_ALIASES:
        if alias in by_key:
            return by_key[alias]
    for label in cleaned:
        key = label.casefold()
        if "transfer" in key or "moharam" in key or key == "depot":
            return label
    raise ValueError(
        f"Could not locate Moharam Bek depot in distance matrix labels={cleaned}."
    )


def validate_distance_matrix(distance_matrix: pd.DataFrame) -> pd.DataFrame:
    """Return a validated square numeric copy of ``distance_matrix`` in road km."""
    if not isinstance(distance_matrix, pd.DataFrame):
        raise ValueError("distance_matrix must be a pandas DataFrame labelled by node id.")
    if distance_matrix.shape[0] == 0 or distance_matrix.shape[1] == 0:
        raise ValueError("distance_matrix is empty.")

    frame = distance_matrix.copy()
    frame.index = frame.index.map(lambda value: str(value).strip())
    frame.columns = frame.columns.map(lambda value: str(value).strip())
    if frame.index.has_duplicates or frame.columns.has_duplicates:
        raise ValueError("distance_matrix node ids must be unique.")
    if set(frame.index) != set(frame.columns):
        raise ValueError(
            "distance_matrix row labels and column labels must match. "
            f"Rows={list(frame.index)}, columns={list(frame.columns)}."
        )

    ordered = list(frame.index)
    frame = frame.loc[ordered, ordered].apply(pd.to_numeric, errors="coerce")
    values = frame.to_numpy(dtype=float)
    if np.isinf(values).any():
        raise ValueError("distance_matrix contains infinite values.")
    if not np.isfinite(values).all():
        raise ValueError("distance_matrix contains NaN or non-numeric values.")
    if (values < 0).any():
        raise ValueError("distance_matrix contains negative distances.")
    if not np.allclose(np.diag(values), 0.0):
        raise ValueError("distance_matrix diagonal must be zero.")

    out = pd.DataFrame(values, index=ordered, columns=ordered)
    out.index.name = "origin"
    out.columns.name = "destination"
    return out


def prepare_problem(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame,
    depot_id: str | None = None,
) -> tuple[str, list[str], pd.DataFrame]:
    """Validate one truck's assigned areas and return ``(depot_id, areas, submatrix)``."""
    matrix = validate_distance_matrix(distance_matrix)
    depot = resolve_depot(matrix.index) if depot_id is None else str(depot_id).strip()
    if depot not in matrix.index:
        raise ValueError(f"Depot {depot!r} is not in the distance matrix.")

    areas: list[str] = []
    seen: set[str] = set()
    for raw in assigned_areas:
        area = str(raw).strip()
        if area == depot:
            raise ValueError("The depot cannot be listed as an assigned collection area.")
        if area in seen:
            raise ValueError(f"Area {area} is duplicated in the assignment.")
        if area not in matrix.index:
            raise ValueError(f"Area {area} is not in the distance matrix.")
        seen.add(area)
        areas.append(area)

    nodes = [depot, *areas]
    return depot, areas, matrix.loc[nodes, nodes].copy()


def route_distance(route: Sequence[str], distance_matrix: pd.DataFrame) -> float:
    """Sum directed road kilometres along ``route``."""
    matrix = validate_distance_matrix(distance_matrix)
    if len(route) <= 1:
        return 0.0
    total = 0.0
    for origin, destination in zip(route, route[1:]):
        start = str(origin).strip()
        end = str(destination).strip()
        if start not in matrix.index or end not in matrix.columns:
            raise ValueError(f"Route leg {start} -> {end} is not in the distance matrix.")
        total += float(matrix.loc[start, end])
    return float(total)


def validate_route(route: Sequence[str], assigned_areas: Sequence[str], depot_id: str) -> None:
    """Verify that ``route`` starts/ends at ``depot_id`` and visits every area once."""
    depot = str(depot_id).strip()
    areas = [str(area).strip() for area in assigned_areas]
    cleaned = [str(node).strip() for node in route]
    if not cleaned:
        raise ValueError("Route is empty.")
    if cleaned[0] != depot:
        raise ValueError(f"Route must start at depot {depot}, got {cleaned[0]}.")

    if not areas:
        if cleaned != [depot]:
            raise ValueError(f"Idle truck must use [{depot}], got {cleaned}.")
        return

    if cleaned[-1] != depot:
        raise ValueError(f"Route must end at depot {depot}, got {cleaned[-1]}.")
    middle = cleaned[1:-1]
    if len(middle) != len(set(middle)):
        raise ValueError(f"Route visits an area more than once: {cleaned}.")
    if set(middle) != set(areas) or len(middle) != len(areas):
        raise ValueError(
            f"Route must visit every assigned area once. Assigned={areas}, route={cleaned}."
        )
    if depot in middle:
        raise ValueError("Depot must appear only at the start and end of the route.")


# ==============================================================================
# SECTION 2: DATA & GIS ROAD-MATRIX INGESTION 
# ==============================================================================

_FALLBACK_AREAS = [
    {"area_id": "A1", "area_name": "Ibrahimia North (Corniche Zone)", "population": 24500, "area_km2": 0.28, "waste_generation_estimate": 0.88, "latitude": 31.2173, "longitude": 29.9269},
    {"area_id": "A2", "area_name": "Ibrahimia South (Tram Station Area)", "population": 31200, "area_km2": 0.34, "waste_generation_estimate": 0.85, "latitude": 31.2150, "longitude": 29.9271},
    {"area_id": "A3", "area_name": "Camp Caesar East (Residential)", "population": 28400, "area_km2": 0.31, "waste_generation_estimate": 0.82, "latitude": 31.2110, "longitude": 29.9213},
    {"area_id": "A4", "area_name": "Mazarita Commercial District", "population": 18600, "area_km2": 0.25, "waste_generation_estimate": 1.15, "latitude": 31.2050, "longitude": 29.9078},
    {"area_id": "A5", "area_name": "Sporting West (High Density)", "population": 34800, "area_km2": 0.38, "waste_generation_estimate": 0.90, "latitude": 31.2211, "longitude": 29.9355},
    {"area_id": "A6", "area_name": "Hadrah North (Mixed Residential)", "population": 22100, "area_km2": 0.29, "waste_generation_estimate": 0.78, "latitude": 31.1974, "longitude": 29.9285},
    {"area_id": "A7", "area_name": "Cleopatra East (Mid Density)", "population": 19500, "area_km2": 0.24, "waste_generation_estimate": 0.84, "latitude": 31.2243, "longitude": 29.9357},
    {"area_id": "A8", "area_name": "Shatby South (University Margin)", "population": 16300, "area_km2": 0.21, "waste_generation_estimate": 0.92, "latitude": 31.2104, "longitude": 29.9151},
]

_FALLBACK_TRUCKS = [
    {"truck_id": "T1", "truck_type": "Medium Rear-Loader Compactor", "capacity_kg": 6000.0, "capacity_m3": 12.0, "number_of_trucks": 1, "cost_per_km_egp": 22.5, "max_range_km": 150.0, "status": "Active"},
    {"truck_id": "T2", "truck_type": "Medium Rear-Loader Compactor", "capacity_kg": 6000.0, "capacity_m3": 12.0, "number_of_trucks": 1, "cost_per_km_egp": 22.5, "max_range_km": 150.0, "status": "Active"},
    {"truck_id": "T3", "truck_type": "Large High-Capacity Compactor", "capacity_kg": 8000.0, "capacity_m3": 16.0, "number_of_trucks": 1, "cost_per_km_egp": 28.0, "max_range_km": 180.0, "status": "Active"},
    {"truck_id": "T4", "truck_type": "Light Mini-Compactor (Narrow Streets)", "capacity_kg": 4000.0, "capacity_m3": 8.0, "number_of_trucks": 1, "cost_per_km_egp": 18.0, "max_range_km": 120.0, "status": "Active"},
]

_FALLBACK_MATRIX_DICT = {
    "origin_id": ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "TRANSFER"],
    "A1": [0.0000, 0.6048, 1.3706, 2.6314, 1.1858, 3.4084, 1.9190, 1.5051, 3.9945],
    "A2": [0.7262, 0.0000, 1.1400, 2.5614, 1.0716, 3.1777, 1.8048, 1.4351, 3.7638],
    "A3": [1.7321, 1.0285, 0.0000, 1.6956, 2.1001, 3.1916, 2.8333, 0.8090, 2.8935],
    "A4": [2.8709, 2.1672, 1.4995, 0.0000, 3.2389, 3.3664, 3.9721, 1.1473, 2.4750],
    "A5": [1.2882, 1.2924, 2.0238, 3.4793, 0.0000, 3.9529, 0.7332, 2.3530, 4.5390],
    "A6": [4.1412, 3.4376, 2.7699, 3.3543, 3.7802, 0.0000, 4.5134, 2.7872, 2.0904],
    "A7": [1.3145, 1.7826, 2.5310, 3.7726, 0.5905, 4.4601, 0.0000, 2.5484, 5.0462],
    "A8": [2.1559, 1.4522, 0.7845, 1.2537, 2.5238, 3.3711, 3.2570, 0.0000, 3.2601],
    "TRANSFER": [4.6320, 3.9284, 3.2606, 2.6526, 5.0000, 2.5087, 5.7332, 2.9084, 0.0000],
}


def load_municipal_data(
    excel_path: str | Path = "Smart_Municipal_Waste_Collection_Data.xlsx",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load Person 1's Areas, Trucks Fleet, and 720-row Daily Waste Demand tables.

    Evaluates Excel formula cells directly in Python so uncached formula fields
    never produce NaNs. Falls back to embedded reference tables if workbook is absent.
    """
    path = Path(excel_path)
    if path.is_file() and openpyxl is not None:
        wb = openpyxl.load_workbook(path, data_only=False)

        ws_a = wb["Areas Data"]
        fallback_coords = {item["area_id"]: (item["latitude"], item["longitude"]) for item in _FALLBACK_AREAS}
        areas_rows = []
        for r in range(6, 14):
            aid = str(ws_a.cell(r, 1).value).strip()
            pop = float(ws_a.cell(r, 3).value)
            km2 = float(ws_a.cell(r, 4).value)
            rate = float(ws_a.cell(r, 6).value)
            lat_val = ws_a.cell(r, 11).value
            lon_val = ws_a.cell(r, 12).value
            try:
                lat, lon = float(lat_val), float(lon_val)
            except (TypeError, ValueError):
                lat, lon = fallback_coords.get(aid, (31.215, 29.927))
            areas_rows.append({
                "area_id": aid,
                "area_name": str(ws_a.cell(r, 2).value).strip(),
                "population": int(pop),
                "area_km2": km2,
                "pop_density": round(pop / km2, 2),
                "waste_generation_estimate": rate,
                "waste_gen_estimate_kg": round(pop * rate, 2),
                "latitude": lat,
                "longitude": lon,
            })
        areas_df = pd.DataFrame(areas_rows)

        ws_t = wb["Trucks Fleet"]
        trucks_rows = []
        for r in range(6, 10):
            cap_kg = float(ws_t.cell(r, 3).value)
            cap_m3 = float(ws_t.cell(r, 4).value)
            trucks_rows.append({
                "truck_id": str(ws_t.cell(r, 1).value).strip(),
                "truck_type": str(ws_t.cell(r, 2).value).strip(),
                "capacity_kg": cap_kg,
                "capacity_m3": cap_m3,
                "waste_density_kg_m3": round(cap_kg / cap_m3, 2),
                "number_of_trucks": int(ws_t.cell(r, 6).value),
                "cost_per_km_egp": float(ws_t.cell(r, 7).value),
                "max_range_km": float(ws_t.cell(r, 8).value),
                "status": str(ws_t.cell(r, 9).value).strip(),
            })
        trucks_df = pd.DataFrame(trucks_rows)

        ws_d = wb["Daily Waste Demand"]
        demand_rows = []
        for r in range(5, ws_d.max_row + 1):
            aid = str(ws_d.cell(r, 2).value or "").strip()
            if aid not in VALID_AREA_IDS:
                continue
            base_kg = float(ws_d.cell(r, 9).value)
            var_factor = float(ws_d.cell(r, 10).value)
            demand_rows.append({
                "record_id": str(ws_d.cell(r, 1).value or f"ROW-{r}").strip(),
                "area_id": aid,
                "area_name": str(ws_d.cell(r, 3).value).strip(),
                "date": str(ws_d.cell(r, 4).value).strip(),
                "day_index": int(ws_d.cell(r, 5).value),
                "day_name": str(ws_d.cell(r, 6).value).strip(),
                "day_type": str(ws_d.cell(r, 7).value).strip(),
                "season": str(ws_d.cell(r, 8).value).strip(),
                "base_kg": base_kg,
                "var_factor": var_factor,
                "waste_kg": round(base_kg * var_factor, 4),
            })
        if demand_rows:
            demand_df = pd.DataFrame(demand_rows).merge(
                areas_df[["area_id", "population", "area_km2", "pop_density"]],
                on="area_id",
                how="left",
            )
        else:
            demand_df = pd.DataFrame()
        return areas_df, trucks_df, demand_df

    areas_df = pd.DataFrame(_FALLBACK_AREAS)
    areas_df["pop_density"] = (areas_df["population"] / areas_df["area_km2"]).round(2)
    areas_df["waste_gen_estimate_kg"] = (
        areas_df["population"] * areas_df["waste_generation_estimate"]
    ).round(2)
    trucks_df = pd.DataFrame(_FALLBACK_TRUCKS)
    demand_df = pd.DataFrame()
    return areas_df, trucks_df, demand_df


def as_distance_df(frame: pd.DataFrame) -> pd.DataFrame:
    """Convert a wide or long road-distance table into a validated square DataFrame."""
    if not isinstance(frame, pd.DataFrame):
        raise ValueError("Distance data must be a pandas DataFrame.")
    table = frame.copy()
    table.columns = [str(col).strip() for col in table.columns]
    names = {col.casefold() for col in table.columns}
    if bool(names & _ORIGIN_NAMES) and bool(names & _DEST_NAMES) and bool(names & _DIST_NAMES):
        cols = {c.casefold(): c for c in table.columns}
        o_col = next(cols[k] for k in _ORIGIN_NAMES if k in cols)
        d_col = next(cols[k] for k in _DEST_NAMES if k in cols)
        v_col = next(cols[k] for k in _DIST_NAMES if k in cols)
        origins = table[o_col].map(lambda v: str(v).strip())
        dests = table[d_col].map(lambda v: str(v).strip())
        dists = pd.to_numeric(table[v_col], errors="coerce")
        nodes = list(dict.fromkeys([*origins.tolist(), *dests.tolist()]))
        square = pd.DataFrame(index=nodes, columns=nodes, dtype=float)
        for o, d, val in zip(origins, dests, dists):
            square.loc[o, d] = val
        return validate_distance_matrix(square)

    first = table.columns[0]
    if first.casefold() in _ORIGIN_NAMES or table[first].dtype == object:
        origins = table[first].map(lambda v: str(v).strip())
        if origins.duplicated().any():
            raise ValueError("Wide distance matrix has duplicate origin ids.")
        table = table.drop(columns=[first])
        table.index = origins
    table.index = table.index.map(lambda v: str(v).strip())
    return validate_distance_matrix(table)


def load_distance_matrix(csv_path: str | Path = "distance_matrix.csv") -> pd.DataFrame:
    """Load Person 2's asymmetric shortest-path road distance matrix (in km)."""
    path = Path(csv_path)
    if path.is_file():
        suffix = path.suffix.casefold()
        raw = pd.read_csv(path, encoding="utf-8-sig") if suffix == ".csv" else pd.read_excel(path)
    else:
        raw = pd.DataFrame(_FALLBACK_MATRIX_DICT)
    matrix = as_distance_df(raw)
    resolve_depot(matrix.index)
    return matrix


def load_area_points(csv_path: str | Path = "area_points_snapped.csv") -> pd.DataFrame:
    """Load Person 2's OSM-snapped coordinates for areas A1..A8 and TRANSFER."""
    path = Path(csv_path)
    if path.is_file():
        return pd.read_csv(path, encoding="utf-8-sig")
    rows = [
        {
            "point_id": r["area_id"],
            "point_name": r["area_name"],
            "snapped_latitude": r["latitude"],
            "snapped_longitude": r["longitude"],
            "snap_status": "FALLBACK",
        }
        for r in _FALLBACK_AREAS
    ]
    rows.append({
        "point_id": "TRANSFER",
        "point_name": "Moharam Bek Transfer Station",
        "snapped_latitude": 31.1924888,
        "snapped_longitude": 29.9168768,
        "snap_status": "FALLBACK",
    })
    return pd.DataFrame(rows)


# ==============================================================================
# SECTION 3: ARTIFICIAL NEURAL NETWORK (ANN) WASTE DEMAND FORECASTER 
# ==============================================================================

class WasteDemandANN:
    """Self-contained wrapper around Person 3's trained Keras ANN (12 -> 16 -> 8 -> 1).

    Loads ``ann_model.keras``, ``preprocessor.pkl``, and ``y_scaler.pkl`` when present,
    and embeds Person 3's exact trained weights and scaler parameters as a deterministic
    NumPy fallback so execution succeeds even without TensorFlow or external pickle files.
    """

    _NUM_MEAN = np.array([24425.0, 0.2875], dtype=np.float64)
    _NUM_SCALE = np.array([6113.049566304857, 0.0584700778176325], dtype=np.float64)
    _DAY_CATEGORIES = ["Weekday", "Weekend"]
    _AREA_CATEGORIES = ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"]
    _Y_MEAN = 23007.366674600694
    _Y_SCALE = 5838.057678462333

    _W1 = np.array([
        [0.33161867, 0.02105417, 0.07607859, 0.24369116, -0.31316966, 0.14977632, 0.34156662, -0.25364560, 0.00476133, 0.05653765, -0.45781696, -0.08781427, 0.49355412, 0.03724959, -0.17029414, 0.46128878],
        [-0.44547692, -0.40401840, 0.19498590, -0.52301389, -0.35104662, 0.33162543, 0.29279014, -0.10393807, 0.31465337, -0.35496840, -0.07037205, -0.02562476, 0.12925059, -0.19688091, -0.35564181, 0.66582370],
        [-0.36116892, 0.04316562, -0.22031826, -0.27164611, 0.13311510, -0.27315047, 0.09091485, 0.19929723, -0.46902996, 0.23621862, -0.08554646, 0.07216564, 0.40606305, -0.12589183, 0.16904382, -0.19875413],
        [-0.34920347, 0.16625373, 0.51611692, 0.28470701, -0.52057946, -0.29879948, 0.18307574, 0.52295774, -0.05944226, 0.02644178, -0.30407965, -0.91399431, 0.33669305, 0.27624607, 0.17252539, 0.56137580],
        [-0.17026648, 0.20771208, -0.09451260, -0.06536259, 0.26268771, 0.29226127, 0.11559930, 0.20887086, 0.39793429, -0.25446141, 0.11309111, -0.37972218, 0.45288333, 0.28238097, -0.11443339, -0.11009684],
        [-0.27946460, 0.37303060, -0.25017408, -0.18787198, -0.24328046, -0.24617039, 0.24682519, 0.40991199, 0.06331584, 0.13918838, 0.04189628, 0.23895784, -0.03045496, -0.34165573, 0.30851126, 0.09836896],
        [0.28058243, 0.39889157, -0.14331041, -0.40653393, 0.44606459, 0.37646821, 0.02021596, -0.09325894, -0.27659488, 0.30673474, -0.41942990, -0.12538359, 0.28378698, -0.04302801, -0.28705287, 0.12267149],
        [-0.02744535, 0.48132852, 0.20454538, -0.30790824, 0.50650722, -0.36737472, -0.31388676, -0.51434344, 0.01574233, -0.74943340, -0.59092999, 0.73637837, 0.14603510, -0.36027780, 0.06403396, -0.34488371],
        [0.11343092, -0.29929566, 0.56466174, -0.20905122, 0.10712999, 0.05204470, -0.28279370, -0.39295447, 0.01346240, 0.17907873, 0.39702588, -0.25805089, -0.28314778, -0.27844197, 0.03914231, 0.58125228],
        [0.27859527, 0.23556156, -0.21221477, 0.57551783, -0.20671466, -0.12363979, 0.20961456, 0.68493062, -0.36158049, 0.09586658, -0.22927298, -0.42487746, 0.37956339, -0.25711146, 0.58037817, 0.10189050],
        [0.06835979, 0.10804755, -0.29107711, 0.69147819, 0.32401568, -0.42419487, 0.32628608, 0.29855412, 0.27878684, -0.04799518, 0.09993587, -0.27218437, -0.07731935, 0.07661834, 0.15245822, 0.75199592],
        [-0.01059759, -0.19308314, 0.35574651, -0.40916783, -0.17418090, 0.45490772, -0.41265497, -0.27099535, -0.19517595, 0.00749215, 0.00783638, -0.34772509, -0.17390031, -0.30226770, 0.20717582, -0.40024370],
    ], dtype=np.float64)
    _B1 = np.array([
        0.0, 0.05121885, 0.25577185, 0.21883899, -0.09167516, 0.03251756, -0.08536477, 0.15517278,
        -0.01839613, 0.22577146, 0.12005173, 0.10982300, 0.03187620, -0.04739187, 0.21054685, 0.24544196,
    ], dtype=np.float64)
    _W2 = np.array([
        [0.47915590, -0.01798213, 0.26609790, 0.24287271, 0.31599927, -0.38132119, 0.20314550, 0.02939880],
        [-0.45822352, -0.10547378, -0.32173574, -0.03232418, 0.10834151, 0.07308717, -0.08555614, -0.50158572],
        [0.50149554, 0.51550448, -0.42049247, 0.35564294, 0.16685280, 0.38929641, -0.01635338, 0.17550850],
        [0.20558128, 0.92295033, -0.03459311, 0.13920309, 0.43879783, -0.03383552, -0.25286150, 0.06189175],
        [0.33209237, 0.32374406, -0.38585234, -0.48715186, -0.25337875, -0.39872548, -0.42504072, -0.15197837],
        [-0.02676540, 0.39572349, -0.04692246, 0.24190006, 0.05725488, 0.48215723, -0.52651030, -0.36783031],
        [-0.07538976, -0.25529048, 0.20448856, 0.21173377, 0.37701914, 0.05081463, 0.28182480, 0.19626024],
        [0.00439345, 0.76462364, 0.08272525, 0.09302628, 0.44486293, -0.32195148, -0.51798034, -0.09792745],
        [0.29254717, -0.19165243, 0.00845421, -0.26402143, 0.23681900, -0.25581467, 0.41766334, 0.03348242],
        [-0.50887787, 0.17872657, 0.18463913, 0.57128435, 0.59056407, -0.33894733, -0.03958612, -0.48169637],
        [0.11937694, 0.22012749, 0.34523332, 0.61313462, 0.48628318, -0.18056798, -0.27035522, 0.19978118],
        [0.13097969, -0.92372626, -0.41868645, 0.05991527, -0.53314936, 0.30145705, -0.18096863, -0.47809863],
        [0.40015310, 0.01128653, 0.10514615, 0.23494332, 0.06617848, -0.22520375, 0.04257032, -0.14793341],
        [0.50880831, -0.08069139, -0.47979084, -0.19133070, 0.03609561, -0.47522646, -0.50277716, -0.18489033],
        [-0.10792750, 0.63693666, -0.51789051, 0.48169565, -0.05040019, 0.13248095, -0.00876457, -0.32005951],
        [0.50454473, -0.31040964, -0.13568486, -0.31675023, 0.35529855, -0.46271551, -0.02746406, 0.00734815],
    ], dtype=np.float64)
    _B2 = np.array([
        0.09083064, 0.17019005, -0.05034940, -0.00495245, -0.07866883, -0.06591198, -0.07007737, -0.08938038,
    ], dtype=np.float64)
    _W3 = np.array([
        [0.76729107], [-0.24157530], [-0.15626407], [-0.58131188],
        [-0.03665851], [0.54360569], [-0.61223978], [-0.01682415],
    ], dtype=np.float64)
    _B3 = np.array([0.13291647], dtype=np.float64)

    def __init__(
        self,
        model_path: str | Path = "ann_model.keras",
        preprocessor_path: str | Path = "preprocessor.pkl",
        y_scaler_path: str | Path = "y_scaler.pkl",
    ) -> None:
        self.backend = "embedded_weights_numpy"
        self.keras_model = None
        self.preprocessor = None
        self.y_scaler = None

        if (
            joblib is not None
            and Path(preprocessor_path).is_file()
            and Path(y_scaler_path).is_file()
        ):
            try:
                self.preprocessor = joblib.load(preprocessor_path)
                self.y_scaler = joblib.load(y_scaler_path)
            except Exception:
                self.preprocessor = None
                self.y_scaler = None

        if Path(model_path).is_file():
            try:
                os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
                from tensorflow.keras.models import load_model  # type: ignore

                self.keras_model = load_model(model_path, compile=False)
                if self.preprocessor is not None and self.y_scaler is not None:
                    self.backend = "keras_saved_model"
            except Exception:
                self.keras_model = None

    def encode_features(self, df: pd.DataFrame) -> np.ndarray:
        """Transform ``[population, area_km2, day_type, area_id]`` into 12 ANN features."""
        if self.preprocessor is not None:
            X = self.preprocessor.transform(df[["population", "area_km2", "day_type", "area_id"]])
            return X.toarray() if hasattr(X, "toarray") else np.asarray(X, dtype=np.float64)

        n = len(df)
        X = np.zeros((n, 12), dtype=np.float64)
        X[:, 0] = (df["population"].to_numpy(dtype=np.float64) - self._NUM_MEAN[0]) / self._NUM_SCALE[0]
        X[:, 1] = (df["area_km2"].to_numpy(dtype=np.float64) - self._NUM_MEAN[1]) / self._NUM_SCALE[1]
        for idx, dt in enumerate(self._DAY_CATEGORIES):
            X[:, 2 + idx] = (df["day_type"].astype(str).to_numpy() == dt).astype(np.float64)
        for idx, aid in enumerate(self._AREA_CATEGORIES):
            X[:, 4 + idx] = (df["area_id"].astype(str).to_numpy() == aid).astype(np.float64)
        return X

    def predict_batch(self, df: pd.DataFrame) -> np.ndarray:
        """Predict daily waste generation (kg/day) for a DataFrame of area/day rows."""
        for _, row in df.iterrows():
            validate_input(row["population"], row["area_km2"], row["day_type"], row["area_id"])
        X = self.encode_features(df)
        if self.keras_model is not None and self.y_scaler is not None:
            y_scaled = self.keras_model.predict(X, verbose=0)
            return self.y_scaler.inverse_transform(y_scaled).flatten().astype(float)

        h1 = np.maximum(0.0, X @ self._W1 + self._B1)
        h2 = np.maximum(0.0, h1 @ self._W2 + self._B2)
        y_scaled = h2 @ self._W3 + self._B3
        if self.y_scaler is not None:
            return self.y_scaler.inverse_transform(y_scaled).flatten().astype(float)
        return (y_scaled.flatten() * self._Y_SCALE + self._Y_MEAN).astype(float)

    def predict_one(self, population: float, area_km2: float, day_type: str, area_id: str) -> float:
        """Predict daily waste generation in kg/day for one area on a Weekday or Weekend."""
        validate_input(population, area_km2, day_type, area_id)
        sample = pd.DataFrame([{
            "population": float(population),
            "area_km2": float(area_km2),
            "day_type": str(day_type),
            "area_id": str(area_id),
        }])
        return float(self.predict_batch(sample)[0])


_DEFAULT_ANN: WasteDemandANN | None = None


def get_ann_model() -> WasteDemandANN:
    """Lazy-initialize and cache Person 3's trained ANN model."""
    global _DEFAULT_ANN
    if _DEFAULT_ANN is None:
        _DEFAULT_ANN = WasteDemandANN()
    return _DEFAULT_ANN


def predict_waste(population: float, area_km2: float, day_type: str, area_id: str) -> float:
    """Person 3's public interface: predict daily waste (kg/day) for one collection area."""
    return get_ann_model().predict_one(population, area_km2, day_type, area_id)


def predict_all_areas(areas_df: pd.DataFrame, day_type: str = "Weekday") -> dict[str, float]:
    """Predict daily waste (kg/day) for all 8 areas (A1..A8) for the requested day_type."""
    if day_type not in VALID_DAY_TYPES:
        raise ValueError(f"day_type must be 'Weekday' or 'Weekend', got {day_type!r}.")
    ann = get_ann_model()
    batch = areas_df[["area_id", "population", "area_km2"]].copy()
    batch["day_type"] = day_type
    preds = ann.predict_batch(batch)
    return {
        str(aid): round(float(val), 2)
        for aid, val in zip(batch["area_id"], preds)
    }


def evaluate_ann_baselines(demand_df: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """Compare Person 3's ANN against Mean Baseline and Linear Regression on 80/20 test split."""
    if demand_df.empty or train_test_split is None or LinearRegression is None:
        return pd.DataFrame()

    ann = get_ann_model()
    X_all = ann.encode_features(demand_df)
    y_all = demand_df["waste_kg"].to_numpy(dtype=float)
    y_ann_all = ann.predict_batch(demand_df)

    indices = np.arange(len(demand_df))
    tr_idx, te_idx = train_test_split(indices, test_size=0.20, random_state=seed)
    y_tr, y_te = y_all[tr_idx], y_all[te_idx]

    mean_pred = np.full_like(y_te, y_tr.mean())
    lr = LinearRegression().fit(X_all[tr_idx], y_tr)
    lr_pred = lr.predict(X_all[te_idx])
    ann_pred = y_ann_all[te_idx]

    rows = []
    for name, preds in [
        ("Mean Baseline", mean_pred),
        ("Linear Regression", lr_pred),
        ("Trained ANN (Person 3)", ann_pred),
    ]:
        mae = float(np.mean(np.abs(y_te - preds)))
        rmse = float(np.sqrt(np.mean((y_te - preds) ** 2)))
        mape = float(np.mean(np.abs((y_te - preds) / y_te)) * 100.0)
        ss_res = float(np.sum((y_te - preds) ** 2))
        ss_tot = float(np.sum((y_te - y_te.mean()) ** 2))
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        rows.append({
            "model": name,
            "test_samples": len(y_te),
            "mae_kg": round(mae, 2),
            "rmse_kg": round(rmse, 2),
            "mape_pct": round(mape, 2),
            "r2_score": round(r2, 4),
        })
    return pd.DataFrame(rows)


# ==============================================================================
# SECTION 4: GENETIC ALGORITHM (GA) CAPACITY-CONSTRAINED TRUCK ASSIGNMENT 
# ==============================================================================

def _parse_predicted_waste(predicted_waste: dict | pd.DataFrame | list[dict]) -> dict[str, float]:
    """Normalize predicted_waste into ``{area_id: waste_kg}``."""
    if isinstance(predicted_waste, dict):
        return {str(k).strip(): float(v) for k, v in predicted_waste.items()}
    if isinstance(predicted_waste, pd.DataFrame):
        id_col = "area_id" if "area_id" in predicted_waste.columns else predicted_waste.columns[0]
        val_col = next(
            (c for c in ["predicted_waste_kg", "waste_kg", "prediction_kg"] if c in predicted_waste.columns),
            predicted_waste.columns[1],
        )
        return dict(zip(predicted_waste[id_col].astype(str).str.strip(), predicted_waste[val_col].astype(float)))
    if isinstance(predicted_waste, list):
        return {
            str(item["area_id"]).strip(): float(item.get("predicted_waste_kg", item.get("waste_kg")))
            for item in predicted_waste
        }
    raise ValueError("predicted_waste must be a dict, DataFrame, or list of dicts.")


def _parse_trucks(trucks: pd.DataFrame | list[dict]) -> list[dict[str, Any]]:
    """Normalize active truck fleet records into individual truck units."""
    if isinstance(trucks, pd.DataFrame):
        records = trucks.to_dict(orient="records")
    elif isinstance(trucks, list):
        records = [dict(t) for t in trucks]
    else:
        raise ValueError("trucks must be a pandas DataFrame or list of dicts.")

    parsed: list[dict[str, Any]] = []
    for row in records:
        tid = str(row.get("truck_id", "")).strip()
        if not tid or tid.upper().startswith("TOTAL"):
            continue
        status = str(row.get("status", "Active")).lower()
        if "inactive" in status or "maintenance" in status:
            continue

        cap = float(row["capacity_kg"])
        if cap <= 0:
            raise ValueError(f"Truck {tid} capacity_kg must be greater than zero.")

        count = int(row.get("number_of_trucks", 1))
        for idx in range(count):
            unit_id = tid if count == 1 else f"{tid}_{idx + 1}"
            parsed.append({
                "truck_id": unit_id,
                "truck_type": str(row.get("truck_type", "Compactor")),
                "capacity_kg": cap,
                "cost_per_km_egp": float(row.get("cost_per_km_egp", row.get("cost_per_km", 20.0))),
                "max_range_km": float(row.get("max_range_km", row.get("max_range", 150.0))),
            })
    return parsed


def _estimate_trip_distance_km(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame | dict | None = None,
) -> float:
    """Estimate one round-trip distance (km) from Moharam Bek Transfer Station through assigned areas."""
    if not assigned_areas:
        return 0.0

    if distance_matrix is not None:
        if isinstance(distance_matrix, pd.DataFrame):
            depot = resolve_depot(distance_matrix.index)
            if all(a in distance_matrix.index for a in assigned_areas):
                dist = float(distance_matrix.loc[depot, assigned_areas[0]])
                for i in range(len(assigned_areas) - 1):
                    dist += float(distance_matrix.loc[assigned_areas[i], assigned_areas[i + 1]])
                dist += float(distance_matrix.loc[assigned_areas[-1], depot])
                return dist
        elif isinstance(distance_matrix, dict):
            depot = resolve_depot(list(distance_matrix.keys()))
            if all(a in distance_matrix for a in assigned_areas):
                dist = float(distance_matrix[depot][assigned_areas[0]])
                for i in range(len(assigned_areas) - 1):
                    dist += float(distance_matrix[assigned_areas[i]][assigned_areas[i + 1]])
                dist += float(distance_matrix[assigned_areas[-1]][depot])
                return dist

    return 6.0 + 1.2 * (len(assigned_areas) - 1)


def evaluate_chromosome(
    chromosome: Sequence[int],
    area_ids: Sequence[str],
    waste_map: dict[str, float],
    truck_list: list[dict[str, Any]],
    distance_matrix: pd.DataFrame | dict | None = None,
    alpha: float = 1.0,
    beta: float = 100.0,
    gamma: float = 500.0,
) -> dict[str, Any]:
    """Compute GA fitness cost with hard per-trip capacity resets at Moharam Bek Transfer Station."""
    num_trucks = len(truck_list)
    truck_areas: dict[int, list[str]] = {t_idx: [] for t_idx in range(num_trucks)}
    uncollected_waste = 0.0

    for area_idx, t_idx in enumerate(chromosome):
        area_id = area_ids[area_idx]
        if 0 <= t_idx < num_trucks:
            truck_areas[t_idx].append(area_id)
        else:
            uncollected_waste += waste_map[area_id]

    total_distance_km = 0.0
    total_cost_egp = 0.0
    total_trips = 0
    range_violation_km = 0.0

    for t_idx, areas in truck_areas.items():
        if not areas:
            continue
        truck = truck_list[t_idx]
        assigned_waste = sum(waste_map[a] for a in areas)
        trips = math.ceil(assigned_waste / truck["capacity_kg"])
        one_trip_km = _estimate_trip_distance_km(areas, distance_matrix)
        truck_km = trips * one_trip_km
        truck_cost = truck_km * truck["cost_per_km_egp"]

        total_trips += trips
        total_distance_km += truck_km
        total_cost_egp += truck_cost

        if truck_km > truck["max_range_km"]:
            range_violation_km += truck_km - truck["max_range_km"]

    fitness_cost = (
        alpha * total_cost_egp
        + beta * uncollected_waste
        + gamma * range_violation_km
    )

    return {
        "fitness_cost": round(fitness_cost, 2),
        "total_cost_egp": round(total_cost_egp, 2),
        "total_distance_km": round(total_distance_km, 2),
        "total_trips": total_trips,
        "uncollected_waste_kg": round(uncollected_waste, 2),
        "capacity_violations": 0,
        "range_violation_km": round(range_violation_km, 2),
        "feasible": (uncollected_waste == 0.0 and range_violation_km == 0.0),
    }


def assign_trucks(
    predicted_waste: dict | pd.DataFrame | list[dict],
    trucks: pd.DataFrame | list[dict],
    distance_matrix: pd.DataFrame | dict | None = None,
    pop_size: int = 40,
    generations: int = 80,
    crossover_rate: float = 0.8,
    mutation_rate: float = 0.15,
    seed: int = 42,
) -> dict[str, Any]:
    """Person 4's Genetic Algorithm: assign areas (A1..A8) to active trucks (T1..T4)."""
    rng = random.Random(seed)
    waste_map = _parse_predicted_waste(predicted_waste)
    truck_list = _parse_trucks(trucks)

    if not waste_map:
        raise ValueError("predicted_waste cannot be empty.")
    if not truck_list:
        raise ValueError("No active trucks available in trucks data.")

    area_ids = sorted(waste_map.keys())
    num_areas = len(area_ids)
    num_trucks = len(truck_list)

    population = [
        [rng.randrange(num_trucks) for _ in range(num_areas)]
        for _ in range(pop_size)
    ]

    best_chrom: list[int] | None = None
    best_eval: dict[str, Any] | None = None
    convergence_history: list[float] = []

    for _ in range(generations):
        scored = []
        for chrom in population:
            ev = evaluate_chromosome(chrom, area_ids, waste_map, truck_list, distance_matrix)
            scored.append((ev["fitness_cost"], chrom, ev))

        scored.sort(key=lambda x: x[0])
        if best_eval is None or scored[0][0] < best_eval["fitness_cost"]:
            best_chrom = list(scored[0][1])
            best_eval = scored[0][2]

        convergence_history.append(best_eval["fitness_cost"])

        next_pop = [list(scored[0][1])]
        if pop_size > 1:
            next_pop.append(list(scored[1][1]))

        while len(next_pop) < pop_size:
            p1 = min(rng.sample(scored, k=min(3, pop_size)), key=lambda x: x[0])[1]
            p2 = min(rng.sample(scored, k=min(3, pop_size)), key=lambda x: x[0])[1]

            if rng.random() < crossover_rate and num_areas > 1:
                cut = rng.randint(1, num_areas - 1)
                c1 = p1[:cut] + p2[cut:]
                c2 = p2[:cut] + p1[cut:]
            else:
                c1, c2 = list(p1), list(p2)

            for child in (c1, c2):
                for i in range(num_areas):
                    if rng.random() < mutation_rate:
                        child[i] = rng.randrange(num_trucks)
                if len(next_pop) < pop_size:
                    next_pop.append(child)

        population = next_pop

    assert best_chrom is not None and best_eval is not None
    assignments: dict[str, list[str]] = {t["truck_id"]: [] for t in truck_list}
    for area_idx, t_idx in enumerate(best_chrom):
        assignments[truck_list[t_idx]["truck_id"]].append(area_ids[area_idx])

    truck_details: dict[str, dict[str, Any]] = {}
    for t in truck_list:
        tid = t["truck_id"]
        areas = assignments[tid]
        w_kg = sum(waste_map[a] for a in areas)
        trips = math.ceil(w_kg / t["capacity_kg"]) if areas else 0
        avg_load = (w_kg / trips) if trips > 0 else 0.0
        util_pct = (avg_load / t["capacity_kg"] * 100.0) if trips > 0 else 0.0
        est_km = trips * _estimate_trip_distance_km(areas, distance_matrix)
        est_cost = est_km * t["cost_per_km_egp"]

        truck_details[tid] = {
            "assigned_areas": areas,
            "total_waste_kg": round(w_kg, 2),
            "capacity_per_trip_kg": t["capacity_kg"],
            "trips_required": trips,
            "avg_load_per_trip_kg": round(avg_load, 2),
            "trip_capacity_utilization_pct": round(util_pct, 1),
            "estimated_distance_km": round(est_km, 2),
            "estimated_cost_egp": round(est_cost, 2),
        }

    return {
        "assignments": assignments,
        "truck_details": truck_details,
        "summary": best_eval,
        "convergence_history": convergence_history,
    }


def baseline_assign_trucks(
    predicted_waste: dict | pd.DataFrame | list[dict],
    trucks: pd.DataFrame | list[dict],
    distance_matrix: pd.DataFrame | dict | None = None,
) -> dict[str, Any]:
    """Deterministic Round-Robin baseline assignment used to benchmark GA."""
    waste_map = _parse_predicted_waste(predicted_waste)
    truck_list = _parse_trucks(trucks)
    area_ids = sorted(waste_map.keys())
    num_trucks = len(truck_list)

    chrom = [i % num_trucks for i in range(len(area_ids))]
    ev = evaluate_chromosome(chrom, area_ids, waste_map, truck_list, distance_matrix)

    assignments = {t["truck_id"]: [] for t in truck_list}
    for area_idx, t_idx in enumerate(chrom):
        assignments[truck_list[t_idx]["truck_id"]].append(area_ids[area_idx])

    return {"assignments": assignments, "summary": ev}


def greedy_assign_trucks(
    predicted_waste: dict | pd.DataFrame | list[dict],
    trucks: pd.DataFrame | list[dict],
    distance_matrix: pd.DataFrame | dict | None = None,
) -> dict[str, Any]:
    """Capacity-proportional Greedy baseline: assigns highest-waste areas to lowest marginal cost trucks."""
    waste_map = _parse_predicted_waste(predicted_waste)
    truck_list = _parse_trucks(trucks)
    area_ids = sorted(waste_map.keys())
    num_trucks = len(truck_list)

    sorted_area_indices = sorted(range(len(area_ids)), key=lambda i: waste_map[area_ids[i]], reverse=True)
    chrom = [-1] * len(area_ids)
    assigned_areas_per_truck: dict[int, list[str]] = {t_idx: [] for t_idx in range(num_trucks)}
    assigned_waste_per_truck: dict[int, float] = {t_idx: 0.0 for t_idx in range(num_trucks)}

    for a_idx in sorted_area_indices:
        aid = area_ids[a_idx]
        w = waste_map[aid]
        best_t = 0
        best_marginal = float("inf")
        for t_idx, truck in enumerate(truck_list):
            old_w = assigned_waste_per_truck[t_idx]
            old_trips = math.ceil(old_w / truck["capacity_kg"]) if old_w > 0 else 0
            old_km = old_trips * _estimate_trip_distance_km(assigned_areas_per_truck[t_idx], distance_matrix)

            new_areas = assigned_areas_per_truck[t_idx] + [aid]
            new_w = old_w + w
            new_trips = math.ceil(new_w / truck["capacity_kg"])
            new_km = new_trips * _estimate_trip_distance_km(new_areas, distance_matrix)

            marginal_cost = (new_km - old_km) * truck["cost_per_km_egp"]
            if new_km > truck["max_range_km"]:
                marginal_cost += 500.0 * (new_km - truck["max_range_km"])
            if marginal_cost < best_marginal:
                best_marginal = marginal_cost
                best_t = t_idx

        chrom[a_idx] = best_t
        assigned_areas_per_truck[best_t].append(aid)
        assigned_waste_per_truck[best_t] += w

    ev = evaluate_chromosome(chrom, area_ids, waste_map, truck_list, distance_matrix)
    assignments = {truck_list[t_idx]["truck_id"]: assigned_areas_per_truck[t_idx] for t_idx in range(num_trucks)}
    return {"assignments": assignments, "summary": ev}


# ==============================================================================
# SECTION 5: ANT COLONY OPTIMIZATION (ACO) & NEAREST NEIGHBOR ROUTING 
# ==============================================================================

DEFAULT_ACO_PARAMS: dict[str, float | int] = {
    "n_ants": 10,
    "n_iterations": 25,
    "alpha": 1.0,
    "beta": 2.0,
    "rho": 0.1,
    "q": 1.0,
    "elitist_weight": 1.0,
    "patience": 10,
}


def nearest_neighbor_route(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame,
    depot_id: str | None = None,
) -> dict[str, Any]:
    """Deterministic nearest-neighbor depot-to-depot tour on Person 2's road matrix."""
    depot = resolve_depot(distance_matrix.index) if depot_id is None else depot_id
    depot, areas, submatrix = prepare_problem(assigned_areas, distance_matrix, depot)
    if not areas:
        route = [depot]
    else:
        remaining = set(areas)
        route = [depot]
        while remaining:
            current = route[-1]
            nxt = min(remaining, key=lambda area: (float(submatrix.loc[current, area]), area))
            route.append(nxt)
            remaining.remove(nxt)
        route.append(depot)

    validate_route(route, areas, depot)
    distance = route_distance(route, submatrix)
    return {
        "route": route,
        "visit_order": route[1:-1] if len(route) > 1 else [],
        "total_distance_km": distance,
        "depot": depot,
    }



[executed on device: wahdans-MacBook-Air.local (c256ef3f-77ab-4c39-9287-ae133c8606e0)]