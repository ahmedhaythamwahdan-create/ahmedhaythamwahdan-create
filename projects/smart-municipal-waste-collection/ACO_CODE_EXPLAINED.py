g"""
ACO CODE — COPY/PASTE STUDY VERSION
Based on Section 5 of smart-waste-management.py.

This is a study/reference copy. The functions below rely on helpers that already
exist earlier in the main project:
    resolve_depot, prepare_problem, route_distance, validate_route

Required imports:
"""
from __future__ import annotations
from itertools import permutations
from typing import Any, Sequence
import time
import numpy as np
import pandas as pd


# 1) DEFAULT SETTINGS
# Purpose: controls how much ACO explores and how pheromones change.
# Professor Q: What do alpha and beta control?
# Answer: alpha = pheromone influence; beta = distance-heuristic influence.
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


# 2) NEAREST-NEIGHBOR BASELINE
# Purpose: repeatedly visits the closest unvisited area; used for comparison.
# Professor Q: Why isn't this enough?
# Answer: It is greedy; the nearest next step may not give the shortest full tour.
def nearest_neighbor_route(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame,
    depot_id: str | None = None,
) -> dict[str, Any]:
    depot = resolve_depot(distance_matrix.index) if depot_id is None else depot_id
    depot, areas, submatrix = prepare_problem(assigned_areas, distance_matrix, depot)

    if not areas:
        route = [depot]
    else:
        remaining = set(areas)
        route = [depot]

        while remaining:
            current = route[-1]
            # Choose the closest unvisited area using directed road distance.
            nxt = min(
                remaining,
                key=lambda area: (float(submatrix.loc[current, area]), area)
            )
            route.append(nxt)
            remaining.remove(nxt)  # Prevent visiting this area again.

        route.append(depot)  # Complete the round trip.

    validate_route(route, areas, depot)
    distance = route_distance(route, submatrix)

    return {
        "route": route,
        "visit_order": route[1:-1] if len(route) > 1 else [],
        "total_distance_km": distance,
        "depot": depot,
    }


# 3) PARAMETER VALIDATION
# Purpose: use defaults, accept overrides, and reject invalid settings.
# Professor Q: Why must rho be between 0 and 1?
# Answer: It is a proportion of pheromone to evaporate.
def _resolve_aco_params(**overrides: float | int | None) -> dict[str, float | int]:
    params: dict[str, float | int] = dict(DEFAULT_ACO_PARAMS)

    for key, value in overrides.items():
        if value is not None:
            params[key] = value

    if (
        int(params["n_ants"]) < 1
        or int(params["n_iterations"]) < 1
        or int(params["patience"]) < 1
    ):
        raise ValueError("n_ants, n_iterations, and patience must be >= 1.")
    if float(params["alpha"]) < 0 or float(params["beta"]) < 0:
        raise ValueError("alpha and beta must be non-negative.")
    if not 0.0 <= float(params["rho"]) <= 1.0:
        raise ValueError("rho must be between 0 and 1.")
    if float(params["q"]) <= 0 or float(params["elitist_weight"]) < 0:
        raise ValueError("q must be > 0 and elitist_weight must be >= 0.")

    params["n_ants"] = int(params["n_ants"])
    params["n_iterations"] = int(params["n_iterations"])
    params["patience"] = int(params["patience"])
    return params


# 4) HEURISTIC / DISTANCE ATTRACTIVENESS
# Purpose: shorter road links receive a larger heuristic value.
# Formula: eta(i,j) = 1 / distance(i,j).
# Professor Q: Difference between pheromone and heuristic?
# Answer: Pheromone is learned from routes; heuristic comes directly from distance.
def _aco_heuristic(distance: np.ndarray) -> np.ndarray:
    eta = np.zeros_like(distance, dtype=float)

    for i in range(distance.shape[0]):
        for j in range(distance.shape[1]):
            if i != j:  # Do not create a move from a node to itself.
                length = float(distance[i, j])
                eta[i, j] = 1.0 / length if length > 0 else 1e6

    return eta


# 5) BUILD ONE ANT'S TOUR
# Purpose: one ant starts at depot, probabilistically visits every area, then returns.
# Professor Q: How do we prevent repeat visits?
# Answer: Each chosen node is removed from the unvisited list with pop().
def _aco_construct_tour(
    rng: np.random.Generator,
    pheromone: np.ndarray,
    heuristic: np.ndarray,
    alpha: float,
    beta: float,
) -> list[int]:
    n_nodes = pheromone.shape[0]
    unvisited = list(range(1, n_nodes))  # Node 0 is the depot.
    tour = [0]
    current = 0

    while unvisited:
        # Weight = pheromone^alpha * heuristic^beta for each allowed next node.
        weights = np.array(
            [
                (pheromone[current, candidate] ** alpha)
                * (heuristic[current, candidate] ** beta)
                for candidate in unvisited
            ],
            dtype=float,
        )

        # Normalize weights to probabilities; use uniform probabilities if invalid.
        if (not np.isfinite(weights).all()) or weights.sum() <= 0:
            probabilities = np.repeat(1.0 / len(unvisited), len(unvisited))
        else:
            probabilities = weights / weights.sum()

        # Randomly sample according to probabilities, rather than always taking max.
        pick = int(rng.choice(len(unvisited), p=probabilities))
        nxt = unvisited.pop(pick)
        tour.append(nxt)
        current = nxt

    tour.append(0)  # Return to depot.
    return tour


# 6) MAIN ACO OPTIMIZER
# Purpose: repeat ant tours, keep the best, and update pheromones.
# Professor Q: Does ACO guarantee the global optimum?
# Answer: No. It is stochastic; compare it with exact brute force on small cases.
def optimize_route(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame,
    depot_id: str | None = None,
    n_ants: int | None = None,
    n_iterations: int | None = None,
    alpha: float | None = None,
    beta: float | None = None,
    rho: float | None = None,
    q: float | None = None,
    elitist_weight: float | None = None,
    patience: int | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    if seed is None and len(list(assigned_areas)) > 1:
        raise ValueError("seed is required for a stochastic ACO run.")

    params = _resolve_aco_params(
        n_ants=n_ants,
        n_iterations=n_iterations,
        alpha=alpha,
        beta=beta,
        rho=rho,
        q=q,
        elitist_weight=elitist_weight,
        patience=patience,
    )

    used_seed = 0 if seed is None else int(seed)
    depot = resolve_depot(distance_matrix.index) if depot_id is None else depot_id
    depot, areas, submatrix = prepare_problem(assigned_areas, distance_matrix, depot)

    # No search needed for zero or one assigned area.
    if len(areas) <= 1:
        route = [depot] if not areas else [depot, areas[0], depot]
        validate_route(route, areas, depot)
        return {
            "route": route,
            "visit_order": route[1:-1] if len(route) > 1 else [],
            "total_distance_km": route_distance(route, distance_matrix),
            "iterations_run": 0,
            "stopped_early": False,
            "parameters": dict(params),
            "seed": used_seed,
        }

    nodes = [depot, *areas]
    distance = submatrix.to_numpy(dtype=float)

    # Nearest Neighbor supplies an initial distance scale and comparison baseline.
    nn_route = nearest_neighbor_route(areas, distance_matrix, depot)
    nn_km = float(nn_route["total_distance_km"])

    # Start all pheromone edges equally; initialize from NN route length.
    tau0 = 1.0 / (len(nodes) * nn_km) if nn_km > 0 else 1.0
    pheromone = np.full((len(nodes), len(nodes)), tau0, dtype=float)
    heuristic = _aco_heuristic(distance)

    rng = np.random.default_rng(used_seed)  # Same seed -> reproducible random choices.
    best_order: list[int] | None = None
    best_distance: float | None = None
    stall = 0
    iterations_run = 0
    stopped_early = False

    for iteration in range(int(params["n_iterations"])):
        iterations_run = iteration + 1
        constructed: list[tuple[list[int], float]] = []
        improved = False

        # Each ant constructs one complete depot-to-depot tour.
        for _ in range(int(params["n_ants"])):
            order = _aco_construct_tour(
                rng, pheromone, heuristic,
                float(params["alpha"]), float(params["beta"])
            )

            # Sum each directed edge in the tour.
            length = sum(
                float(distance[s, e]) for s, e in zip(order, order[1:])
            )
            constructed.append((order, length))

            # Store a new global best if this route is shorter.
            if best_distance is None or length + 1e-9 < best_distance:
                best_order = order
                best_distance = length
                improved = True

        assert best_order is not None and best_distance is not None

        # Evaporate rho fraction of all previous pheromone.
        pheromone *= 1.0 - float(params["rho"])

        # Every ant deposits Q / route_length on the directed edges it used.
        for order, length in constructed:
            if length > 0:
                dep = float(params["q"]) / length
                for s, e in zip(order, order[1:]):
                    pheromone[s, e] += dep

        # Elitist reinforcement: extra deposit on the best-so-far route.
        if best_distance > 0 and float(params["elitist_weight"]) > 0:
            elite_dep = (
                float(params["elitist_weight"])
                * float(params["q"])
                / best_distance
            )
            for s, e in zip(best_order, best_order[1:]):
                pheromone[s, e] += elite_dep

        # Keep values positive to avoid numerical underflow.
        np.maximum(pheromone, 1e-12, out=pheromone)

        # Stop if no new best route is found for 'patience' iterations.
        if improved:
            stall = 0
        else:
            stall += 1
            if stall >= int(params["patience"]):
                stopped_early = True
                break

    assert best_order is not None
    route = [nodes[idx] for idx in best_order]  # Convert indices back to area IDs.
    validate_route(route, areas, depot)

    return {
        "route": route,
        "visit_order": route[1:-1],
        "total_distance_km": route_distance(route, distance_matrix),
        "iterations_run": iterations_run,
        "stopped_early": stopped_early,
        "parameters": dict(params),
        "seed": used_seed,
    }


# 7) RUN ACO FOR EACH GA-ASSIGNED TRUCK
# Purpose: GA chooses truck assignments; this function optimizes each truck's visit order.
# Professor Q: What is the difference between GA and ACO?
# Answer: GA chooses which truck serves each area; ACO orders the visits for that truck.
def optimize_all_routes(
    ga_output: dict[str, Any],
    distance_matrix: pd.DataFrame,
    depot_id: str | None = None,
    seed: int = 42,
    **aco_params: Any,
) -> dict[str, Any]:
    if not isinstance(ga_output, dict) or "assignments" not in ga_output:
        raise ValueError("ga_output must contain an 'assignments' dict.")

    assignments = ga_output["assignments"]
    depot = resolve_depot(distance_matrix.index) if depot_id is None else depot_id
    params = dict(DEFAULT_ACO_PARAMS)
    params.update({k: v for k, v in aco_params.items() if v is not None})
    details = ga_output.get("truck_details") or {}

    routes: dict[str, dict[str, Any]] = {}

    for truck_id in sorted(assignments):
        areas = [str(a).strip() for a in assignments[truck_id]]

        aco = optimize_route(
            areas,
            distance_matrix,
            depot_id=depot,
            seed=int(seed),
            n_ants=params["n_ants"],
            n_iterations=params["n_iterations"],
            alpha=params["alpha"],
            beta=params["beta"],
            rho=params["rho"],
            q=params["q"],
            elitist_weight=params["elitist_weight"],
            patience=params["patience"],
        )

        # Run the baseline for the same assigned areas.
        nn = nearest_neighbor_route(areas, distance_matrix, depot)
        aco_km = round(float(aco["total_distance_km"]), 4)
        nn_km = round(float(nn["total_distance_km"]), 4)

        saving_pct = (
            ((nn_km - aco_km) / nn_km * 100.0) if nn_km > 0 else 0.0
        )

        truck_det = details.get(str(truck_id)) or {}
        trips_req = (
            int(truck_det["trips_required"])
            if "trips_required" in truck_det
            else (0 if not areas else 1)
        )

        # Validate route structure and independently recalculate its distance.
        try:
            validate_route(aco["route"], areas, depot)
            feasible = (
                abs(
                    route_distance(aco["route"], distance_matrix)
                    - aco["total_distance_km"]
                ) <= 1e-6
            )
        except ValueError:
            feasible = False

        routes[str(truck_id)] = {
            "route": aco["route"],
            "visit_order": aco["visit_order"],
            "total_distance_km": aco_km,
            "nn_distance_km": nn_km,
            "saving_vs_nn_pct": round(saving_pct, 2),
            "ga_trips_required": trips_req,
            "feasible": feasible,
        }

    total_aco = round(sum(item["total_distance_km"] for item in routes.values()), 4)
    total_nn = round(sum(item["nn_distance_km"] for item in routes.values()), 4)

    return {
        "depot": depot,
        "seed": int(seed),
        "parameters": params,
        "routes": routes,
        "summary": {
            "total_distance_km": total_aco,
            "total_nn_distance_km": total_nn,
            "n_trucks_used": sum(
                1 for item in routes.values() if item["visit_order"]
            ),
            "all_routes_feasible": all(
                item["feasible"] for item in routes.values()
            ),
        },
    }


# 8) EXACT OPTIMUM FOR SMALL ROUTES
# Purpose: brute force tries every order; used to evaluate ACO on small problems.
# Professor Q: Why limit to 8 areas?
# Answer: Possible orders grow factorially (n!), so brute force becomes expensive.
def brute_force_optimal_km(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame,
    depot_id: str | None = None,
) -> float:
    depot = resolve_depot(distance_matrix.index) if depot_id is None else depot_id
    depot, areas, _ = prepare_problem(assigned_areas, distance_matrix, depot)

    if len(areas) > 8:
        raise ValueError("Brute force is limited to 8 areas.")
    if not areas:
        return 0.0

    best = None
    for order in permutations(areas):
        d = route_distance([depot, *order, depot], distance_matrix)
        if best is None or d < best:
            best = d

    assert best is not None
    return float(best)


# 9) COMPARE ACO, NEAREST NEIGHBOR AND EXACT OPTIMUM
# Purpose: repeat ACO with different seeds and measure route quality and runtime.
# Professor Q: Does one good run prove the algorithm is consistently good?
# Answer: No; multiple seeds show variation, average performance and best performance.
def compare_aco_vs_nn(
    assigned_areas: Sequence[str],
    distance_matrix: pd.DataFrame,
    n_trials: int = 30,
    seed: int = 42,
    depot_id: str | None = None,
    **aco_params: Any,
) -> dict[str, Any]:
    depot = resolve_depot(distance_matrix.index) if depot_id is None else depot_id
    nn = nearest_neighbor_route(assigned_areas, distance_matrix, depot)
    exact_km = brute_force_optimal_km(assigned_areas, distance_matrix, depot)

    distances: list[float] = []
    runtimes: list[float] = []
    routes: list[list[str]] = []

    for trial in range(n_trials):
        t0 = time.perf_counter()
        res = optimize_route(
            assigned_areas,
            distance_matrix,
            depot_id=depot,
            seed=int(seed) + trial,
            **aco_params,
        )
        runtimes.append(time.perf_counter() - t0)
        distances.append(float(res["total_distance_km"]))
        routes.append(list(res["route"]))

    arr = np.asarray(distances, dtype=float)
    best_idx = int(np.argmin(arr))
    nn_km = float(nn["total_distance_km"])
    best_km = float(arr[best_idx])
    saving_pct = ((nn_km - best_km) / nn_km * 100.0) if nn_km > 0 else 0.0

    return {
        "nn_distance_km": nn_km,
        "nn_route": nn["route"],
        "exact_optimal_km": exact_km,
        "best_km": best_km,
        "mean_km": float(arr.mean()),
        "std_km": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        "worst_km": float(arr.max()),
        "best_route": routes[best_idx],
        "mean_runtime_s": float(np.mean(runtimes)),
        "n_trials": n_trials,
        "saving_best_vs_nn_pct": saving_pct,
        "gap_to_exact_pct": (
            (best_km - exact_km) / exact_km * 100.0 if exact_km > 0 else 0.0
        ),
    }


# HARD QUESTIONS — QUICK ANSWERS
# Q: Why is the distance matrix asymmetric?
# A: Real road distances can differ by direction because of one-way streets and road layout.
#
# Q: Why use probabilities instead of always choosing the nearest node?
# A: Randomized selection explores alternatives and avoids a purely greedy route.
#
# Q: What if alpha = 0?
# A: Pheromone has no effect; selection depends on the distance heuristic.
#
# Q: What if beta = 0?
# A: Distance heuristic has no effect; selection depends on pheromone.
#
# Q: Can ACO return a longer route than Nearest Neighbor?
# A: Yes. It is stochastic and does not guarantee improvement.
#
# Q: Why compare with brute force?
# A: It gives the exact optimum for small cases, so we can measure ACO's optimality gap.
#
# Q: Does this model re-optimize each capacity-limited trip separately?
# A: No. The pipeline computes one route per truck and repeats its distance for the
#    required number of trips. This is a simplifying assumption in the current model.
#
# Q: Does the code use live traffic or GPS?
# A: No. It uses a prepared road-distance matrix and does not fetch live traffic.

[executed on device: wahdans-MacBook-Air.local (c256ef3f-77ab-4c39-9287-ae133c8606e0)]