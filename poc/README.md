# EcoTrace — Digital Twin proof of concept

Goes from the survey export, through a data pipeline and an agent-based Digital Twin, to an interactive dashboard.
There is nothing to install: it needs Python 3 (standard library only) and a web browser.

## Run it

```bash
# 1. Rebuild the data whenever new survey responses come in (re-download the Google Form export first)
python pipeline/build_data.py ../ewaste.xlsx                             # .csv exports also work

# 2. Open the dashboard
dashboard/index.html          # double-click, or open in any browser
dashboard/index.html?demo=1   # also pre-loads the 5 preset scenarios into "Compare"
```

## What's inside

| Path | What it does |
|---|---|
| `pipeline/build_data.py` | Reads the .xlsx/.csv export, maps questions to fields, splits multi-select answers, cleans PIN codes, flags data-quality issues, computes shares with Wilson 95% CIs. Writes `data/survey_clean.json` and `dashboard/data.js`. |
| `dashboard/sim.js` | Simulation engine. Seeded, so results are reproducible. Runs in the browser and in Node. |
| `dashboard/app.js`, `charts.js`, `style.css`, `index.html` | The dashboard. Plain JS/SVG with no external libraries, works offline, light and dark themes. |
| `tests/` | `node --test tests/sim.test.js` (8 tests) · `python -m unittest discover -s tests` (7 tests) |

### Dashboard tabs
1. **Survey insights.** Every question as a bar chart with 95% CIs, a table view and the data-quality flags.
2. **Digital twin.** Scenario levers: centres, centre placement, doorstep pickup, vans and capacity, cash, data deletion, exchange offers, awareness. Shows KPIs (mean and P5–P95 across Monte Carlo runs), a network map with household profiles on hover, where stored devices end up, why households weren't collected, daily flows and the doorstep queue.
3. **Compare scenarios.** Save scenarios or add the presets, compare them side by side, export to CSV.
4. **Assumptions & method.** Every non-survey parameter is editable here, along with the answer-to-lever mapping and the limitations.

## Model in one paragraph
Each simulated household is a random resample of a real respondent (with replacement). It uses that respondent's answers for:
- how many devices it stores
- its preferred channel
- how far it will travel
- its stated willingness
- its motivators
- its main barrier

Each household picks a channel: doorstep pickup, its nearest drop-off centre (if within its stated distance), or none. Its participation probability is a base value set by its stated willingness. That value goes up when the scenario offers one of its motivators or removes its main barrier.

Doorstep requests go into a first-in-first-out queue with a fixed daily capacity. Requests that wait past the patience limit are cancelled. Vans run nearest-neighbour routes from a depot. The whole simulation is repeated with different seeds, and results are reported as the mean and the 5th–95th percentile across runs.

## Limitations: read these before quoting any number
- **n = 14 so far (target 250).** Resampling can't add information the sample doesn't have.
- **Assumptions, not survey data:** the willingness-to-probability conversion, the incentive lifts, patience, the road factor and the whole geography. They are labelled and editable in the dashboard.
- **Geography is synthetic.** It is not linked to the real PIN-code locations.
- **Not modelled:** costs, recycler capacity, device weight and material value, environmental impact, the informal sector.
- **Use it to compare scenarios.** Outputs rank scenarios under the same assumptions. They are not forecasts.

## Next steps
1. Fix the survey form: enforce the pick limits on the motivator (2) and feature (3) questions, and separate "prefer doorstep" from the distance question.
2. Replace the assumptions with researched values, cited (BBA team).
3. Add real geography: geocode PIN codes and centre sites, and use road distances.
4. Add a cost model (cost per km, cost of each incentive) so the dashboard can show cost per device collected.
