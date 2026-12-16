# Smart Municipal Waste Collection System

An academic software project exploring how predictive modelling and metaheuristic optimization can support municipal waste collection planning in an Alexandria pilot area.

The Python application combines three stages:

1. **ANN demand estimation** — predicts daily waste demand for eight collection zones using population, area, day type, and zone features.
2. **Genetic Algorithm (GA) fleet assignment** — assigns zones to available truck types while considering capacity, operating cost, uncollected demand, and range constraints.
3. **Ant Colony Optimization (ACO) routing** — determines a depot-to-depot visit order for each truck using an asymmetric road-distance matrix.

The project includes a Streamlit dashboard, command-line execution, deterministic random seeds, benchmark comparisons, and CSV/PNG result exports.

## My technical focus

I worked on understanding and explaining the optimization implementation, particularly the ACO routing stage. The code and supporting study notes cover route construction, pheromone updates, heuristic desirability, parameter effects, early stopping, route validation, and comparisons with Nearest Neighbor and exact brute-force solutions for small instances.

This is an academic project. The repository presents the implementation as a project artifact and does not imply production deployment or live municipal integration.

## Architecture

```text
Prepared area / fleet / road-distance inputs
                    |
                    v
          ANN waste-demand estimate
                    |
                    v
        GA truck-to-area assignment
                    |
                    v
       ACO route optimization per truck
                    |
                    v
     Feasibility checks, KPIs, benchmarks
                    |
          +---------+---------+
          |                   |
          v                   v
   Streamlit dashboard    CLI + CSV/PNG
```

## Key engineering concepts

- Input validation and data normalization
- Pandas-based tabular data processing
- A NumPy neural-network inference fallback
- Genetic algorithm representation and fitness evaluation
- ACO probabilistic route construction and pheromone evaporation/deposition
- Directed/asymmetric road-distance modelling
- Reproducible stochastic experiments with fixed seeds
- Baseline evaluation against Nearest Neighbor and exact search on small cases
- Feasibility checks for routes and fleet constraints
- Streamlit dashboard and command-line interface

## Repository structure

- `smart-waste-management.py` — unified application, CLI, optimization algorithms, and Streamlit dashboard entry point.
- `ACO_CODE_EXPLAINED.py` — annotated ACO study/reference extract. It depends on shared helpers in the main application and is not a standalone executable.
- `requirements.txt` — Python dependencies.
- `docs/PROJECT_NOTES.md` — data assumptions, limitations, and reproducibility notes.

## Setup

Python 3.10+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\\Scripts\\activate     # Windows PowerShell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run the command-line pipeline

```bash
python smart-waste-management.py --day-type Weekday --trials 1 --seed 42 --no-plots
```

Run both weekday and weekend scenarios with the benchmark suite:

```bash
python smart-waste-management.py --day-type Both --trials 30 --seed 42
```

### Launch the dashboard

```bash
streamlit run smart-waste-management.py
```

Then open the local URL printed by Streamlit (normally `http://localhost:8501`).

## Input data and limitations

The application can load prepared files when they are present:

- `Smart_Municipal_Waste_Collection_Data.xlsx`
- `distance_matrix.csv`
- `area_points_snapped.csv`

Those external source files were not present in the reviewed project folder. The application therefore contains embedded fallback/reference data for eight Alexandria zones, truck specifications, road distances, and map coordinates. In fallback mode, the historical demand table is empty; historical ANN-versus-baseline evaluation is consequently skipped. ANN predictions still run using embedded model parameters.

The code does **not** fetch live traffic, GPS, OSM routes, IoT sensor feeds, or municipal systems. Results are simulations based on prepared or embedded inputs, not live operational recommendations.

## Reproducibility

Use the same `--seed` value to make stochastic runs repeatable. Increase `--trials` to examine variability across random seeds. ACO is stochastic and does not guarantee the global optimum; the project compares it with a greedy Nearest Neighbor baseline and exact brute-force solutions for small routing instances.

## Notes

- The current model optimizes one route per truck and repeats its distance for the required trips; it does not independently re-optimize every capacity-limited trip.
- Brute-force route evaluation is restricted to small instances because the number of permutations grows factorially.
- TensorFlow is not required for the NumPy inference fallback.
