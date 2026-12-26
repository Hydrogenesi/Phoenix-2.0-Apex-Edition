---
title: 'cold_fold_engine: A deterministic, verifiable plate-pipeline state machine in Python'
tags:
  - Python
  - deterministic systems
  - finite-state machines
  - reproducibility
  - design by contract
authors:
  - given-names: James Paul
    surname: Stanley
    suffix: Jr.
    orcid: '0000-0003-1898-6907'
    affiliation: 1
affiliations:
  - name: Independent Researcher, United States
    index: 1
date: 26 December 2026
bibliography: paper.bib
---

# Summary

Many computer models run as a sequence of stages, where each stage takes the
output of the one before it. When such a model reports "success," a user
often cannot tell whether every stage did its work or whether some stages were
silently skipped. `cold_fold_engine` is a small Python library that
makes each stage's outcome explicit and makes whole runs exactly repeatable.
Every stage, called a *plate*, states what it needs before it may run, what it
changes, and what must be true afterwards. Each plate then reports whether it
completed, was blocked waiting for earlier stages, or failed. A run produces a
cryptographic fingerprint of everything that happened, so anyone can confirm
that a second run is identical to the first. The library needs only the Python
standard library. It is the computational core of the author's Cold Fold
framework, but the stage contract and trace do not depend on that framework.

# Statement of need

Reproducibility is a basic requirement of computational research
[@sandve2013]. A staged script undermines it when a stage's result is a
hard-coded success value. The prototype from which this package was rebuilt
had exactly that defect: every stage returned `COMPLETE` unconditionally, so a
passing run carried no information. `cold_fold_engine` addresses this with
three commitments:

1. **Outcomes that can fail.** A plate returns `COMPLETE` (postconditions
   hold), `BLOCKED` (preconditions unmet; state untouched), or `FAILED` (the
   plate produced illegal state; the run aborts). Separating expected waiting
   from defects makes partial progress visible. In the default scenario, five
   of nine plates legitimately block on the first pass.
2. **Determinism checked by machine.** Transitions contain no randomness,
   clock reads, or I/O. `Trace.digest()` computes SHA-256 over the canonical
   JSON of the full trace, so a test can assert a run's identity rather than
   rely on the author's claim. Reference digests are kept in
   the repository.
3. **Computed, not declared, behaviour.** The default substrate has 127 nodes,
   the Mersenne prime $2^7 - 1$. Every attempt to split it evenly leaves a
   residue, which is banked as a dimensionless *tension* token. Stalls
   therefore follow from arithmetic that can be checked by hand. A governor
   halts the run when banked tension exceeds a fixed cap.

The target audience is researchers and developers who build staged or iterated
models and need auditable, replayable runs. They can define their own plates
and pass them to the engine as a pipeline. The package makes no physical
claims: its state variables are dimensionless integer tokens without units.

# State of the field

General-purpose Python state-machine libraries such as `transitions`
[@transitions] and `python-statemachine` [@pystatemachine] model states and
event-triggered transitions, following the statechart tradition [@harel1987].
Workflow managers such as Snakemake [@molder2021] orchestrate file-based
pipelines and can rerun stages when their inputs change. To the author's
knowledge, none of these combines, by default, (a) per-stage contracts in the design-by-contract sense
[@meyer1992], with a *blocked* outcome distinct from *failure*, (b) immutable
state threaded through pure transitions, and (c) a built-in digest of the
full execution trace. The two state-machine libraries attach states and
callbacks to a mutable model object. Adding these guarantees there would mean
working against that central design, not extending it. A small, dedicated
engine was therefore built, and its contribution is this combination of
guarantees.

# Software design

`EngineState` is a frozen dataclass. A plate cannot mutate shared state and
must return a new state through `evolve()`. This choice costs some allocation,
but it is what makes the trace digest meaningful and replay safe. The `Plate`
base class splits each stage into `check`, `apply`, and `verify`. The runner
calls `apply` only when `check` returns no reasons, and it marks the result
`FAILED` if `verify` reports any violation. Execution order follows data
dependency rather than plate number: plate 4 must run after plate 3 and before
plate 5, which `default_pipeline()` encodes explicitly. `Runtime` steps the
pipeline one plate at a time under a scripted list of `Perturbation`s, so
disturbances are part of the recorded input and not a source of randomness.
`CosmogenicEngine` runs whole passes and acts as governor. A blocked plate does
not end a pass, so the user sees every gate that did not open. A failed plate
or a governor trip halts the run, because continuing would compound an illegal
state. \autoref{fig:trace} shows these outcomes in the default scenario.

Smaller iterated examples (`relativistic`, `collapse`, `demo`) share a common
`Cycle` base; the first two names describe the shape of the iteration, not
physical processes. The `pytest` suite covers plate contracts, cycle behaviour,
state validation, digest stability, and release consistency. A separate CI job
runs it against the built wheel.

![Default runs of the engine. (a) Outcome of each plate on the first and second pass. (b) Band and echo counters over a scripted run that seals, is reopened at step 60, and seals again. (c) Banked tension over the same run; an injection at step 95 exceeds the governor's cap of 64 and halts it.\label{fig:trace}](state_machine_trace.png)

# Research impact statement

The engine's present research use is within the author's own work. The TAU
runtime, a separate package in the same repository, depends on it: TAU refuses
to start its core until an engine run shows that the required stage has
completed. It stores the run's digest, and it will not restore a saved record
unless a fresh engine run reproduces it. No use by other research groups is
known at the time of writing.

The near-term significance rests on materials others can check now. Version
7.1.0 is publicly released with a wheel and a source distribution. The
repository provides an API reference, runnable examples, and a script that
compares an installed copy with the published reference digests. Continuous
integration runs the tests on Linux and Windows with Python 3.10 to 3.14. New
plates and pipelines can be added without changing the engine, which lets other
staged models adopt the same outcome contract and trace digest.

# AI usage disclosure

Generative AI tools were used throughout this software and paper. The host
repository, Phoenix-2.0-Apex-Edition, had 389 commits on its main branch on
26 December 2026. Of these, 153 name GitHub Copilot's coding agent as author or
co-author and 100 name Anthropic Claude; together they cover 252 commits.
Commits made with AI help but not labelled as such are not in that count.

GitHub Copilot's coding agent contributed code and documentation to the wider
repository. Anthropic Claude (model claude-opus-5-5, through Claude Code)
rebuilt the engine from the author's prototype files and configuration, and
wrote most of its tests, continuous-integration checks, release tooling,
documentation and the first draft of this paper. Claude Code was also used to
fact-check and edit the final manuscript.

The author made the core design decisions: the plate model, the three outcomes
(`COMPLETE`, `BLOCKED`, `FAILED`), the determinism and digest requirements,
and every statement about the Cold Fold framework. The author reviewed, edited
where needed, and validated the AI-assisted code, tests and text, and takes
responsibility for them.

# Acknowledgements

This work received no external funding.

# References
