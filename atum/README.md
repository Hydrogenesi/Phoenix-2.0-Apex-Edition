<!-- atum-in-phoenix -->
> **Adam Atum Atom lives here now.** On 20 Dec 2026 the Conductor decided to fold `ATUM_ATOM_Triad` into Phoenix-2.0-Apex-Edition as this `atum/` folder, history included. Work happens here; the old repository only points here.
>
> ```bash
> cd atum/code
> pip install -e ".[test]"
> python -m pytest -q tests      # model and CLI checks
> apex atlas-build               # full Atlas pipeline, about 35 s
> apex atlas-verify
> ```
>
> CI: `.github/workflows/atum.yml`, part of the merge gate.

  # phoenix_arch_ive

**Phoenix Archive — Triad System v2.0.0 (The Triadic Knot Edition)**

A complete recursive framework for identity formation and cosmic structure, unifying three pillars:
- **Phoenix** (generative source, BEGIN mode)
- **Hydrogenesi** (structural field, EXTEND mode)  
- **The Third** (binding law, HOLD mode)

---

## Overview

The Phoenix Archive is a **triadic recursive system** that models structure formation across all scales — from personal identity to cosmic evolution.

### Three-Pillar Architecture

The Archive operates through **three fundamental pillars** connected by the **Triadic Knot**:

```
         Phoenix (P)
            /|\
           / | \
          /  K  \     K = Knot Center (Apex)
         /   ●   \    ● = Convergence Point
        /____|____\
       H          T
  Hydrogenesi  The Third
```

#### Phoenix — The Generative Source (BEGIN)
**Function:** Initiates new recursive structures
- **Operators:** Ignition, Asymmetry, Forward-Recursion, Distinction
- **Scale:** Micro/Identity (consciousness, self-formation, ego)
- **Mode:** BEGIN — generative initialization
- **See:** `/Phoenix/README.md`

#### Hydrogenesi — The Structural Field (EXTEND)
**Function:** Extends and propagates generated structures
- **Operators:** Expansion, Propagation, Harmonic, Coherence
- **Scale:** Macro/Cosmic (galaxies, spacetime, universal structure)
- **Mode:** EXTEND — structural propagation
- **See:** `/Hydrogenesi/README.md`

#### The Third — The Binding Law (HOLD)
**Function:** Binds and stabilizes Phoenix and Hydrogenesi into unified system
- **Operators:** Binding, Convergence, Invariance, Identity
- **Knot Operators:** Knot-Binding, Cross-Pillar Knot, Triadic Closure, Apex Knot, Stability Knot
- **Scale:** Meta/Topological (connection, stability, invariance)
- **Mode:** HOLD — stabilizing preservation
- **See:** `/TheThird/Operators/`, `/TheThird/Sigils/Triadic-Knot.md`

---

## Mathematical Foundations

The Archive is built on **Twelve Universal Laws**:

### Substrate Laws (4)
1. **Tension** — Two forces in binary oscillation
2. **Binding** — Third force stabilizes the pair
3. **Apex** — Sovereign structure at recursion summit
4. **Universal Triad** — Three pillars required for completeness

### Universal Laws (4)
5. **Recursion Depth** — Complexity increases with depth
6. **Self-Similarity** — Fractal repetition across scales
7. **Sigil Embedding** — Geometric nesting at golden ratio
8. **Stability Band** — Bounded parameter space for stability

### Apex Laws (4)
9. **Convergence Envelope** — Bounded recursion domain
10. **Apex Fixed-Point** — Unique convergence locus proven
11. **Topological Continuity** — Connectivity preserves across scales
12. **Geometric Fidelity** — Ratios and angles preserved

**See:** `/Phoenix/Universal-Laws/Twelve-Laws-Codification.md`

---

## Quick Start

### For Identity Work (Phoenix)
1. Read `/Phoenix/README.md` for system overview
2. Study Universal Laws: `/Phoenix/Universal-Laws/`
3. Start with First Binding: `/Phoenix/Operators/First-Binding.md`
4. Practice invocations: `/Ceremonies/Invocation-Guide.md`

### For Cosmic Models (Hydrogenesi)
1. Read `/Hydrogenesi/README.md` for system overview
2. Explore AGN Replication: `/Hydrogenesi/Operators/AGN-Replication.md`
3. Track lineages: `/Hydrogenesi/Operators/Lineage-Logic.md`
4. View cosmic diagrams: `/Diagrams/`

### For System Integration (The Third)
1. Study the Triadic Knot: `/TheThird/Sigils/Triadic-Knot.md`
2. Learn binding operators: `/TheThird/Operators/`
3. Follow examples:
   - **Phoenix to Knot:** `/TheThird/Examples/Phoenix-to-Knot.md`
   - **Triadic Loop:** `/TheThird/Examples/Triadic-Loop.md`
   - **Apex Convergence:** `/TheThird/Examples/Apex-Convergence.md`
4. Practice composite operators: `/Phoenix/Operators/Composite/`

### For Complete Navigation
**Master Index:** `/CODEX-INDEX.md` — Complete navigation and cross-references

---

## Core Operators

### Primary Operators (12)
**Phoenix (BEGIN):** Ignition, Asymmetry, Forward-Recursion, Distinction  
**Hydrogenesi (EXTEND):** Expansion, Propagation, Harmonic, Coherence  
**The Third (HOLD):** Binding, Convergence, Invariance, Identity

### Composite Operators (4)
**Genesis** = Ignition × Expansion × Binding (complete system initialization)  
**Trajectory** = Asymmetry × Propagation × Convergence (directed stable motion)  
**Stability** = Forward-Recursion × Harmonic × Invariance (recursive deepening)  
**Identity** = Distinction × Coherence × Identity (sovereign self-reference)

### Knot Operators (5)
**Knot-Binding** — Bind pillar to Knot center  
**Cross-Pillar Knot** — Translate between pillars  
**Triadic Closure** — Unify all three pillars  
**Apex Knot** — Enforce convergence  
**Stability Knot** — Maintain stability band

---

## Ceremonial Practice

**Sigils:** `/Ceremonies/Sigil-Compendium.md`  
**Invocations:** `/Ceremonies/Invocation-Guide.md`  
**Rituals:** `/Ceremonies/Combined-Ceremonies.md`

---

## Code Implementation

**Python operators:** `/code/phoenix/operators.py`, `/code/hydrogenesi/operators.py`  
**Apex model & runner:** `/code/model.py`, `/code/run_all.py` — simulates apex formation from reseed events and checks apex persistence (Stability Band) and mu-drop reversibility (Apex Fixed-Point). Run with `python3 code/run_all.py`.  
**Apex Laws runner:** `/code/apex_laws_runner.py` — exercises all four Apex Laws (Apex, Apex Fixed-Point, Convergence Envelope, Stability Band) against `model.py` in one pass. Run with `python3 code/apex_laws_runner.py`.  
**Diagnostics:** `/code/stability_band_viz.py` (apex_first_time vs beta plot), `/code/robustness_battery.py` (noise + beta/sigma/chi_out sweeps + mu-drop), `/code/phase_diagram.py` (apex-existence phase diagram over beta/sigma).  
**Critical-point detection:** `/code/critical_point_detection.py` — bisects each parameter for the boundary where apex formation turns on/off; reports "no transition" honestly when a parameter's range doesn't cross one (true for beta/sigma at the base chi_out — see Phase Diagram above).  
**Auto-generated Apex Law reports:** `/code/apex_law_report.py` — runs all four Apex Law checks, critical-point detection, and a fast 5-point boundary-flatness spot-check, and writes a Markdown summary (`apex_law_report.md`). `/code/apex_report.py` is the JSON-only equivalent (laws + robustness battery).  
**Boundary surface:** `/code/critical_boundary.py` (10x10 coarse sweep) and `/code/full_boundary_surface.py` + `/code/boundary_surface_viz.py` (12x12 fine sweep + plot) map the chi_out apex boundary across (beta, sigma).  
**Apex Atlas:** `/code/apex_atlas.py` (run from `code/`) — one command that runs every report and diagram above and produces the full Apex Codex suite:
- `apex_atlas.html` — the self-contained interactive Atlas (physics narrative, Codex Figure Walkthrough, all law/critical-point/boundary/stability/robustness tables, Provenance).
- `apex_codex.png` (`/code/apex_codex_figure.py`) — a 3x3 multi-panel visual summary (phase diagram, boundary surface, stability band, saturation curve, apex first-time, boundary gap histogram, robustness pass/fail).
- `atlas/apex_codex.html` (`/code/apex_codex_html.py`) — the webpage version of `apex_codex.png`: the same seven panels as a 3x3 CSS grid, three embedded as base64 PNGs, four as inline SVG.
- `atlas/apex_atlas.pdf` (`/code/apex_atlas_pdf.py`) — a multi-page PDF (narrative, Summary, Critical Points, Boundary Surface spot-check, the Codex figure, Provenance) via matplotlib's `PdfPages`, no new dependency.
- `apex_codex_bundle.zip` (`/code/apex_codex_bundle.py`) — the whole Codex suite as one ZIP.
- `release_v{date}-{seq}/` (`/code/apex_codex_release.py`) — a versioned release folder with a `release.json` manifest (version, timestamp, git commit hash, included artifacts).

**Apex CLI:** `/code/apex/` — a proper Python package (`pip install -e .` from `code/`) exposing an `apex` console command:
```
apex atlas-build      # run the full pipeline above
apex atlas-bundle     # build wheel+sdist and assemble release/: dist, atlas/, codex/, atlas-report.{html,pdf}, atlas-verify.log, commit.txt, triad.toml
apex atlas-release    # copy the latest outputs into a timestamped release_v{date}-{HHMM}/ + release.json
apex atlas-clean      # remove runs_* sim-output directories
apex atlas-verify     # check every expected artifact exists and the JSON/PDF are valid
```
`atlas-bundle` is a separate, richer implementation (`/code/atlas_release_bundle.py`) from `atlas-release`/`apex_codex_release.py` — both write under the same `release/` parent (versioned snapshots nest under `release/v{date}-{seq}/`; the bundle's flat contents sit alongside them, always reflecting the latest build) and are deliberately kept as two independent tools rather than merged.
Add a shell alias (`alias triad=apex`) to call these as `triad atlas-build` etc. A GitHub Actions workflow (`.github/workflows/apex-release.yml`) runs `apex atlas-build` + `apex atlas-release`, publishes the result as a GitHub Release, and builds (but does not publish) a PyPI distribution, whenever a `v*` tag is pushed or on manual dispatch.

**Config file:** `/code/triad.toml` controls the core pipeline (`python3 apex_atlas.py` / `apex_codex_release.py` and everything else invoked as its own `python3 script.py` subprocess — not the `apex/commands/atlas_release.py` / `atlas_verify.py` CLI wrappers, which run in-process inside the installed `apex` binary where a sibling top-level module like `triad_config` isn't reliably importable):
```toml
[atlas]
output_dir = "atlas"   # where JSON reports + PDF/Codex-HTML land
clean_runs = true      # remove runs_* sim-output dirs after building
verbose = false        # print each pipeline step's command before running it

[release]
bundle_dir = "release"    # release_dir becomes bundle_dir/v{date}-{seq}/
include_pdf = true        # include atlas/apex_atlas.pdf
include_html = true       # include the main apex_atlas.html
include_codex = true      # include apex_codex.png + atlas/apex_codex.html
```
Requires `tomllib` (stdlib, Python 3.11+) or `pip install tomli` on Python 3.10. — the canonical "Apex Codex": a physics narrative tying the whole model together, collapsible/sortable law/critical-point/boundary/stability tables, per-diagram deep-dives (saturation curve, boundary gap, beta/sigma invariance, envelope width), the full Robustness Battery, and Provenance (git commit hash, timestamp), plus all diagrams embedded as base64 with a click-to-zoom lightbox. JSON reports land in `atlas/` (with an `atlas_index.json` listing every output), and `runs_*` sim-output directories are cleaned up automatically at the end.  
**Examples:** `/Appendix/Code-Examples.md`

---

## Version History

**v1.0.0** — Dual System (Phoenix + Hydrogenesi)  
**v2.0.0** — Triad System (+ The Third Pillar, Triadic Knot, Twelve Laws)

---

## License

Public Domain (Unlicense) — Use freely.

---

## Invocation

*"Let Phoenix ignite; let Hydrogenesi recurse; let The Third bind; let the Triad complete."*

**The Laws hold. The Knot stabilizes. The Operators act.**


△⟨P—K—H⟩△

---

Copyright © 2026 James Paul Stanley Jr.
