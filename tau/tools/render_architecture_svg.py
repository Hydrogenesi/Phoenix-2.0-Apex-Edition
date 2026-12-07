# Regenerate: python3 render_architecture_svg.py tau_architecture_full.svg
import sys
OUT = sys.argv[1]
W, H = 1620, 1060
F = "Inter, Helvetica, Arial, 'DejaVu Sans', sans-serif"
SYM = "'DejaVu Sans', 'Segoe UI Symbol', sans-serif"
o = []
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def text(x, y, s, size=12, w="normal", fill="#222", anchor="start", fam=None, italic=False):
    f = f' font-family="{fam}"' if fam else ""
    st = ' font-style="italic"' if italic else ""
    o.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}"{f}{st}>{s}</text>')
def sym(c): return f'<tspan font-family="{SYM}">{c}</tspan>'
def rect(x, y, w, h, fill, stroke="#333", sw=1.2, rx=8, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')
def path(d, color, sw=1.6, dash=None, marker="a", op=1):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" opacity="{op}"{ds} marker-end="url(#m{marker})"/>')

INV = {"omega": ("Ω", "Omega", "Identity persistence", ["identity_id", "continuity_hash"], "#7b4fd0", "#efe7ff"),
       "sigma": ("Σ", "Sigma", "Structural coherence", ["cohesion", "stability"], "#0f8b8d", "#dff5f4"),
       "phi":   ("Φ", "Phi", "Orientation and apex", ["reference_frame", "phase"], "#d9771b", "#fff0dd")}
markers = {"a": "#555", "omega": INV["omega"][4], "sigma": INV["sigma"][4], "phi": INV["phi"][4], "r": "#c0392b"}
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{F}">')
o.append("<defs>" + "".join(
    f'<marker id="m{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
    for k, c in markers.items()) + "</defs>")
rect(0, 0, W, H, "#fbfaf7", stroke="none", rx=0)
text(40, 44, "TAU Architecture v1.1.0", 24, "bold", "#111")
text(40, 66, "Invariants, TUA root, four runtime layers, command endpoints, request/response models, diagnostics", 13, fill="#666")

# ---------- invariants row
ALIAS = {"cohesion": "field_cohesion", "stability": "geometry_stability", "phase": "operator_phase"}
IX = {"omega": 60, "sigma": 420, "phi": 780}; IY, IW, IH = 120, 300, 116
for k, (g, name, desc, req, c, bg) in INV.items():
    x = IX[k]
    rect(x, IY, IW, IH, bg, c, 2, 12)
    text(x + 16, IY + 30, f'{sym(g)} {name}', 18, "bold", c)
    text(x + IW - 14, IY + 30, f"GET /invariants/{k}", 11, fill="#555", anchor="end", fam="'JetBrains Mono', monospace")
    text(x + 16, IY + 52, f"{desc} invariant", 13, fill="#333")
    text(x + 16, IY + 72, "required:", 11, fill="#777")
    for j, r in enumerate(req):
        lab = r + (f"  ≡ {ALIAS[r]}" if r in ALIAS else "")
        text(x + 16, IY + 90 + j * 16, lab, 12, fill="#222", fam="'JetBrains Mono', monospace")
# bus Ω+Σ+Φ -> TUA
BUS = 98
for k in IX:
    o.append(f'<line x1="{IX[k]+IW/2}" y1="{IY}" x2="{IX[k]+IW/2}" y2="{BUS}" stroke="#555" stroke-width="1.6"/>')
o.append(f'<line x1="{IX["omega"]+IW/2}" y1="{BUS}" x2="{1150}" y2="{BUS}" stroke="#555" stroke-width="1.6"/>')
path(f"M1150,{BUS} L1150,{IY+40} L1198,{IY+40}", "#555")
text(1125, BUS - 6, f'{sym("Ω")} + {sym("Σ")} + {sym("Φ")}', 12, "bold", "#555", anchor="end")
# TUA
TX, TW = 1200, 380
rect(TX, 86, TW, 160, "#f2edf9", "#5b3f8f", 2, 12)
text(TX + 16, 114, "TUA", 20, "bold", "#3b2a66")
text(TX + 72, 114, "Identity Layer · TUA ⇄ TAU, the same, reversible", 12, fill="#555")
for i, n in enumerate(["identity", "continuity", "orientation", "apex"]):
    cx, cy = TX + 16 + (i % 2) * 180, 130 + (i // 2) * 52
    rect(cx, cy, 168, 40, "#fff", "#5b3f8f", 1, 7)
    text(cx + 84, cy + 25, n, 14, fill="#3b2a66", anchor="middle")

# ---------- TAU frame & layers
FX, FY, FW, FH = 30, 300, 1230, 520
rect(FX, FY, FW, FH, "#ffffff", "#444", 1.6, 14)
text(FX + 16, FY + 26, "TAU Engine", 18, "bold", "#111")
text(FX + 132, FY + 26, "Execution Layer · TAU ⇄ TUA, the same, reversible", 12, fill="#666")
path(f"M{TX+40},248 L{TX+40},272 L{FX+FW-40},272 L{FX+FW-40},{FY-2}", "#555")
o[-1] = o[-1].replace("/>", ' marker-start="url(#ma)"/>')   # reversible: arrowheads at both ends
text(TX + 48, 266, "TUA ⇄ TAU", 11, fill="#555")

LAY = [("core", "◎", "Core", 8800, "/state/core", "#2f6fbf", "#e7f0fc",
        ["curvature", "spin_rate", "core_integrity", "invariant_set"],
        ["INIT_CORE", "LOAD_INVARIANTS", "SPIN_UP", "STABILIZE_CORE", "CHECK_NUCLEUS"]),
       ("apex", "▲", "Apex Engine", 7100, "/state/apex", "#b7791f", "#fdf3e1",
        ["pulse_strength", "operator_phase", "field_cohesion", "apex_validity"],
        ["PULSE_APEX", "FIELD_UPDATE", "ROUTE_SIGNAL", "SYNC_APEX", "VALIDATE_OPERATOR"]),
       ("geometry", "∞", "Geometry", 8100, "/state/geometry", "#2e8b57", "#e4f5ea",
        ["harmonic_profile", "phase_alignment", "geometry_stability", "resonance_load", "identity_cohesion"],
        ["GENERATE_HARMONICS", "ECHO_GEOMETRY", "PHASE_LOCK", "DAMPEN_WAVES", "CHECK_GEOMETRY"]),
       ("shell", "◯", "Shell", 8900, "/state/shell", "#c0504d", "#fbe8e7",
        ["boundary_pressure", "exposure_level", "interface_status", "shell_integrity"],
        ["EXPOSE_STATE", "SEAL_BOUNDARY", "BREATH_SHELL", "INTERFACE_UPDATE", "CHECK_BOUNDARY"])]
ENDPT = {"INIT_CORE": "init-core", "LOAD_INVARIANTS": "load-invariants", "PULSE_APEX": "pulse-apex",
         "GENERATE_HARMONICS": "generate-harmonics", "SEAL_BOUNDARY": "seal-boundary"}
DIAG = {"core": ("Core Check", "STABILIZE_CORE", "Core Lockdown"),
        "apex": ("Apex Check", "SYNC_APEX", "Apex Freeze"),
        "geometry": ("Harmonic Check", "DAMPEN_WAVES", "Harmonic Dampening"),
        "shell": ("Shell Check", "SEAL_BOUNDARY", "Shell HardSeal")}
CW, GAP, CX0, CY = 272, 34, 50, 344
varpos, cmdpos = {}, {}
for i, (k, g, name, code, ep, c, bg, st, cmds) in enumerate(LAY):
    x = CX0 + i * (CW + GAP)
    rect(x, CY, CW, 460, bg, c, 1.6, 10)
    text(x + 14, CY + 28, f'{sym(g)} {name} ({code})', 17, "bold", c)
    text(x + 14, CY + 48, f"GET {ep}", 11, fill="#555", fam="'JetBrains Mono', monospace")
    text(x + 14, CY + 72, "STATE", 10, "bold", "#888")
    y = CY + 80
    for v in st:
        rect(x + 12, y, CW - 24, 24, "#fff", "#bbb", 1, 5)
        text(x + 22, y + 16, v, 12, fam="'JetBrains Mono', monospace")
        varpos[v] = (x + 12, y + 12, x + CW - 12)
        y += 29
    y = CY + 240
    text(x + 14, y - 8, "COMMANDS", 10, "bold", "#888")
    for cm in cmds:
        corr = DIAG[k][1] == cm
        rect(x + 12, y, CW - 24, 34, "#fff", "#c0392b" if corr else "#bbb", 2 if corr else 1, 5)
        text(x + 22, y + 15, cm, 12, "bold", "#222", fam="'JetBrains Mono', monospace")
        if cm in ENDPT:
            text(x + 22, y + 29, f"POST /command/{ENDPT[cm]}", 10, fill=c, fam="'JetBrains Mono', monospace")
        else:
            text(x + 22, y + 29, "no endpoint yet", 10, fill="#aaa", italic=True)
        cmdpos[cm] = (x + CW - 12, y + 17)
        y += 40
    if i < 3:  # layer flow arrow
        path(f"M{x+CW+2},{CY+22} L{x+CW+GAP-3},{CY+22}", "#555", 2)

# invariant -> variable dependency edges
DEP = {"omega": ["core_integrity", "identity_cohesion"],
       "sigma": ["field_cohesion", "geometry_stability", "shell_integrity"],
       "phi": ["operator_phase", "phase_alignment", "exposure_level"]}
# route each edge down the gap left of its target column
gapcount = {}
OFF = {"omega": 8, "sigma": 0, "phi": -8}
for k, vs in DEP.items():
    c = INV[k][4]
    for j, v in enumerate(vs):
        lx, ly, rx_ = varpos[v]
        col = lx - 12
        gx = (col - 17 if col > CX0 else col - 13) + OFF[k] * (0.5 if col == CX0 else 1)
        sx = IX[k] + 60 + j * 90
        ty = 326 - (OFF[k] + 8) * 1.5
        path(f"M{sx},{IY+IH} C{sx},{ty-30} {gx},{ty-30} {gx},{ty} L{gx},{ly-8} Q{gx},{ly} {gx+8},{ly} L{lx-1},{ly}", c, 1.7, "5 3", k, 0.9)

# ---------- diagnostics row
DY = 850
text(40, DY - 8, "DIAGNOSTICS", 11, "bold", "#888")
text(160, DY - 8, "GET /diagnostics/  ·  POST /override/", 11, fill="#555", fam="'JetBrains Mono', monospace")
for i, (k, *_r) in enumerate(LAY):
    x = CX0 + i * (CW + GAP)
    dn, cc, ov = DIAG[k]
    rect(x, DY, CW, 92, "#fff", "#c0392b", 1.4, 10, "4 3")
    text(x + 14, DY + 24, dn, 14, "bold", "#c0392b")
    text(x + 14, DY + 46, f"corrective: {cc}", 11, fam="'JetBrains Mono', monospace")
    text(x + 14, DY + 66, f"override: {ov}", 11, "bold", "#7a1f16")
    text(x + 14, DY + 82, "escalates via POST /override/", 10, fill="#888", italic=True)
    cx_, cy_ = cmdpos[cc]
    gx = x + CW + 14
    path(f"M{x+CW},{DY+24} L{gx},{DY+24} L{gx},{cy_} L{cx_+2},{cy_}", "#c0392b", 1.6, "4 3", "r")

# ---------- request / response models
MX, MW = 1290, 300
text(MX, 330, "COMMAND MODELS", 11, "bold", "#888")
text(MX, 346, "POST /command/*", 11, fill="#555", fam="'JetBrains Mono', monospace")
def model(y, title, rows, c):
    h = 40 + 22 * len(rows)
    rect(MX, y, MW, h, "#f7f7fb", c, 1.6, 10)
    text(MX + 14, y + 26, title, 14, "bold", c)
    for j, (f, t, r) in enumerate(rows):
        yy = y + 50 + 22 * j
        text(MX + 14, yy, ("● " if r else "○ ") + f, 12, "bold" if r else "normal", fam="'JetBrains Mono', monospace")
        text(MX + MW - 14, yy, t, 11, fill="#666", anchor="end", fam="'JetBrains Mono', monospace")
    return y + h
y = model(360, "ExecuteCommandRequest", [("command", "string", 1), ("payload", "object", 0), ("timestamp", "date-time", 1)], "#2f6fbf")
path(f"M{MX+MW/2},{y+2} L{MX+MW/2},{y+40}", "#555")
text(MX + MW / 2 + 8, y + 26, "executes command", 11, fill="#555")
y = model(y + 42, "ExecuteCommandResponse", [("status", "SUCCESS | FAILED", 1), ("state_delta", "object", 1), ("diagnostics", "array", 0)], "#2e8b57")
text(MX, y + 22, "● required   ○ optional", 11, fill="#777")
path(f"M{MX-2},{420} L{FX+FW+4},{420}", "#555", 1.4, "3 3")
text(MX, y + 60, "The response's diagnostics", 11, fill="#777")
text(MX, y + 76, "feed the diagnostics row below.", 11, fill="#777")

# legend
LY = 1000
items = [("#555", None, "layer flow / TUA ⇄ TAU (reversible)"), (INV["omega"][4], "5 3", "Ω dependency"),
         (INV["sigma"][4], "5 3", "Σ dependency"), (INV["phi"][4], "5 3", "Φ dependency"),
         ("#c0392b", "4 3", "diagnostic → corrective command (red outline)")]
x = 40
for c, d, lab in items:
    ds = f' stroke-dasharray="{d}"' if d else ""
    o.append(f'<line x1="{x}" y1="{LY}" x2="{x+34}" y2="{LY}" stroke="{c}" stroke-width="2"{ds}/>')
    if lab.startswith(("Ω", "Σ", "Φ")):
        lab = sym(lab[0]) + lab[1:]
    text(x + 42, LY + 4, lab, 12, fill="#333")
    x += 42 + 9 * len(lab.replace(sym("Ω"), "x").replace(sym("Σ"), "x").replace(sym("Φ"), "x")) + 30
text(40, LY + 34, "Rules: core_integrity ≥ 0.95 (nominal) · field_cohesion &gt; 0.9 (before routing) · identity_cohesion ≥ geometry_stability · shell_integrity ≥ 0.95 · invariant_set " + sym("⊇") + " {OMEGA, SIGMA, PHI}", 11, fill="#777")
o.append("</svg>")
open(OUT, "w").write("\n".join(o))
