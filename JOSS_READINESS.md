# JOSS readiness: Cold Fold Engine in Phoenix 2.0 Apex Edition

Checked 26 December 2026 against the JOSS paper, submission, review and policy pages.

| Requirement | Status | Notes |
|---|---|---|
| OSI license | ✅ | MIT, © 2026 James Paul Stanley Jr. |
| Paper sections, metadata and length | ✅ | `cold-fold-engine/paper/`. All required sections, no placeholders, within 750–1750 words |
| Tests, CI and documentation | ✅ | 78 engine tests, 91% line coverage; Linux and Windows, Python 3.10–3.14 |
| Contributing guide, changelog, tagged release | ✅ | `CONTRIBUTING.md`, `CHANGELOG.md`, `cold-fold-v7.1.0` |
| ORCID | ✅ | In `paper.md` and both `CITATION.cff` files |
| AI usage disclosure | ✅ | Tools, scope and author verification stated |
| Public for more than six months | ⚠️ | The repository has been public since 3 Feb 2026, but the engine was first committed on 27 Nov 2026 |
| Active development across that period | ⚠️ | 389 commits: 182 in February, none in April, 95 in December. JOSS checks commit distribution |
| Evidence of research use | ❌ **Main risk** | Only the author's TAU runtime uses the engine. No publications or outside users yet. JOSS can reject on this before review |
| Zenodo DOI | Later | JOSS asks for the archive and its DOI after a successful review |

## Earliest sensible submission

Editors may count the six months from the engine's first commit, which gives
late May 2027. Use the time to keep developing in public and to gather evidence
of research use: a preprint or study that runs the engine, or an outside user
who opens an issue.

## Before submitting

- Update the paper's date, and the commit counts in its AI usage disclosure.
- Add any new research use to the paper's research impact statement.
- Remove the committed build outputs: `Phoenix-2.0-Apex-Edition-v2.0.0-apex.zip`,
  `dist/` and `hydrogenesis.egg-info/`, and add these paths to `.gitignore`.
- Correct any AI-written text that misstates your views.
