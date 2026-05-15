
# How to Run the Phantom Consensus Engine on a New Computer

## Prerequisites

| Requirement | Details |
|---|---|
| **Python** | Version 3.8 or higher (tested on 3.12) |
| **Git** | Any recent version |
| **OS** | Windows, macOS, or Linux |
| **External libraries** | **None** — uses only the Python standard library |

No `pip install` is needed. The `requirements.txt` file states: *"No external dependencies required."*

---

## Step 1: Clone the Repository

```bash
git clone https://github.com/mayankvermacs24-droid/phantom-consensus.git
cd phantom-consensus/ps5-main
```

---

## Step 2: Project Structure

```
ps5-main/
├── src/                          # Core engine source code
│   ├── consensus_engine.py       # Main entry point (6-stage pipeline)
│   ├── data_loader.py            # Stage 1: Loads JSON + CSV files
│   ├── data_cleaner.py           # Stage 2: Sanitizes, normalizes, deduplicates
│   ├── feature_engine.py         # Stage 3: Computes relationship scores & viability
│   ├── strategic_logic.py        # Stage 4: Trojan Horse, Poison Pill, alliance detection
│   ├── consensus_builder.py      # Stage 5: Builds final consensus agreement
│   └── output_formatter.py       # Stage 6: Formats and saves JSON output
│
├── api/
│   └── run.py                    # Vercel serverless function (POST /api/run)
│
├── public/
│   └── index.html                # Interactive visualization dashboard
│
├── data/
│   ├── raw/                      # Sample input data (4 files)
│   └── output/                   # Generated output
│
├── tests/                        # Evaluation & scoring suite
│   ├── run_all.py                # Main test runner (public + hidden tests)
│   ├── test_public.py            # 13 public format validation tests
│   ├── test_hidden.py            # 18 hidden strategic correctness tests
│   └── generate_scenarios.py     # Auto-generates test scenario data
│
├── server.py                     # Local dev server
├── vercel.json                   # Vercel deployment config
├── APPROACH.md                   # Detailed technical approach
├── RESULTS.md                    # Results analysis & output explanation
├── LIMITATIONS.md                # Known limitations
├── ISSUES.md                     # All 20 issues addressed
└── requirements.txt              # Dependencies (none needed)
```

---

## How the Engine Thinks — Decision-Making Pipeline

It is a deterministic rule-based strategic analysis engine. There is no training, no neural network, and no randomness. Given the same input data, it always produces the same output. The "intelligence" comes from hand-crafted heuristics that mimic political strategy.

The engine processes raw political data through a **6-stage pipeline**:

### Stage 1 — Load Raw Data
Reads 4 input files: `representatives.json`, `proposals.json`, `objections.json`, and `relations.csv`.

### Stage 2 — Clean & Sanitize

| Problem | How the Engine Handles It |
|---|---|
| `"REP_001"` vs `"rep_001"` vs `" rep_004"` | Strips whitespace, lowercases all IDs |
| `influence: "70"` (string) | Casts safely via `int(float(value))` |
| `influence: null` | Defaults to 50 (midpoint) |
| `influence: 150` (out of range) | Clamps to 100 |
| `severity: "high"` (text) | Maps: high=8, medium=5, low=2, critical=10 |
| Duplicate entries | Keeps first occurrence |
| Ghost references (non-existent sponsors/reps) | Removes entirely |

### Stage 3 — Engineer Features

**Relationship Score:** `trust * (1 - betrayal_prob)` — trust=90 + betrayal=0.9 = score **9** (dangerous). trust=85 + betrayal=0.05 = score **80.75** (reliable).

**Objection Weight:** `sum(severity * objector_influence)` — a powerful rep's objection matters more.

**Proposal Viability:** `priority * (1 - controversy)` where controversy = normalized objection weight.

### Stage 4 — Strategic Analysis

**Trojan Horse Detection:** Reps with high influence + high betrayal are excluded. They look attractive but will destabilize the agreement.

**Poison Pill Detection:** Proposals with high controversy or majority opposition are rejected, even if they have high priority.

**Alliance Detection:** Requires bidirectional trust above threshold, symmetry check, top-partner ranking, and no severe policy conflict.

**Faction Infiltrator Detection:** Reps claiming faction membership but betraying same-faction peers are flagged.

### Stage 5 — Build Consensus

Proposals ranked by viability, capped at 2. Supporters selected by coherence, objection burden, betrayal risk, and influence. Excluded strategic risks are never included.

### Stage 6 — Format & Save Output

Writes `consensus_output.json` and `detailed_report.json`.

---

## Pipeline Logs

When you run `python src/consensus_engine.py`, you see the full decision trail:

```
============================================================
  PHANTOM CONSENSUS ENGINE
============================================================

[STAGE 1] Loading raw data...
  Loaded: 8 representatives, 6 proposals, 8 objections, 16 relations

[STAGE 2] Cleaning and sanitizing data...
[CLEAN] Removing proposal 'prop_005' — ghost sponsor 'rep_099'
[CLEAN] Removing objection — ghost rep 'rep_099'
  After cleaning: 6 representatives, 4 proposals, 6 objections, 15 relations

[STAGE 3] Engineering features...
  Computed: relationship scores, objection weights, viability scores
    prop_001: priority=8.0, controversy=0.154, viability=6.764, objectors=1
    prop_002: priority=10,  controversy=0.138, viability=8.618, objectors=1
    prop_003: priority=9.5, controversy=0.071, viability=8.824, objectors=1
    prop_004: priority=10,  controversy=0.293, viability=7.073, objectors=3

[STAGE 4] Applying strategic filters...
[STRATEGY] Trojan Horse detected: rep_005 (avg_betrayal=0.57)
[STRATEGY] Trojan Horse detected: rep_006 (avg_betrayal=0.78)
[STRATEGY] Poison Pill rejected: prop_004 (controversy=0.29, viability=7.07, objectors=3)
[STRATEGY] Alliance detected: rep_001 <-> rep_004 (scores: 80.8 / 88.2)

[STAGE 5] Building consensus...
[CONSENSUS] Selected proposals: ['prop_003', 'prop_002']
[CONSENSUS] Supporting reps: ['rep_003', 'rep_002', 'rep_004']
[CONSENSUS] Alliances: [['rep_001', 'rep_004']]

  ENGINE COMPLETE — 0.004 seconds
```

---

## Step 3: Run the Engine

```bash
# Default (sample data)
python src/consensus_engine.py

# Custom data
python src/consensus_engine.py <path_to_data_dir> <path_to_output_dir>
```

---

## Step 4: Run the Web Dashboard (Local)

```bash
python server.py
```

Opens http://localhost:8080 automatically. Click **"Run with Sample Data"** or upload custom files.

---

## Deploy to Vercel (Live URL)

1. Push this repo to GitHub
2. Go to [vercel.com](https://vercel.com) → **Add New Project**
3. Import the GitHub repository
4. Set **Root Directory** to `ps5-main`
5. Click **Deploy**

Vercel will automatically:
- Serve `public/index.html` as the static dashboard
- Deploy `api/run.py` as a serverless Python function at `/api/run`
- Bundle `src/` and `data/` with the function

No build commands or install steps needed.

---

## Step 5: Run the Test Suite

```bash
python tests/run_all.py src
```

Scores out of 100 with tier grades: **S** (>=90) / **A** (>=75) / **B** (>=60) / **C** (>=45) / **D** (>=30) / **F** (<30).

---

## Quick Start

```bash
git clone https://github.com/mayankvermacs24-droid/phantom-consensus.git
cd phantom-consensus/ps5-main
python src/consensus_engine.py      # Run engine
python server.py                     # Web dashboard (local)
python tests/run_all.py src          # Run tests
```

---

## Troubleshooting

| Issue | Solution |
|---|---|
| `ModuleNotFoundError` | Run from within the `ps5-main/` directory |
| `FileNotFoundError` | Verify data directory has all 4 files |
| `python` not recognized | Try `python3` or add Python to PATH |

---

## Input Data Format

**representatives.json:** `[{ "id": "rep_001", "name": "Senator Aria", "faction": "Progressives", "influence": 85 }]`

**proposals.json:** `[{ "id": "prop_001", "title": "Infrastructure Act", "sponsor": "rep_001", "priority": 8 }]`

**objections.json:** `[{ "rep_id": "rep_003", "proposal_id": "prop_001", "severity": 7 }]` (severity: 1-10 or "high"/"medium"/"low")

**relations.csv:** `from,to,trust,rivalry,betrayal_prob`
