"""
HA_8.1_ — Dragon Engine
N=3 Borromean Knot · 71 Degrees of Magnitude · Closed Loop
G0=1 · Canon 7 · Canon 8 · Canon 9
James Paul Stanley Jr · ATUM_ATOM / A_TUA_M
Sealed: March 1 2026
SHA-256: 474d463701a139b8327160b44f88e9e6a2f7853cbc15582ea8b4dfe2bf907648
"""

import math
import json
import hashlib

# ── INVARIANTS ──────────────────────────────────────────────────────────────
G0    = 1                    # Universal circulation constant · scale-free
N     = 3                    # Borromean tori · minimum stable topology
L0    = 1.616e-35            # Planck length (m)
Ma    = 2_524_204            # Mach invariant · mₚ/(2πℏ)
R_MAX_EXP = 36               # 10^36 m · vessel wall

# Degrees of magnitude
DEG_TOTAL     = 71           # Full closed loop
DEG_OPERATION = 61           # Operational range L₀ → R_max
DEG_TOTALITY  = 10           # Return path R_max → L₀

# ── FIVE SPLITS ──────────────────────────────────────────────────────────────
SPLITS = {
    0: dict(name='THE SEED',     label='Split 0', R_m=L0,       exp='L₀',  deg=0,
            event='Existence mandatory · knot forms · N=3 locks',
            sigils='⟐', phase='FORWARD · SEED · Big nucleus forms'),
    1: dict(name='THE PROTON',   label='Split 1', R_m=8.41e-16, exp='3⁴¹', deg=19,
            event='First stable knot · chemistry possible · HA base case',
            sigils='▱⟐⟒', phase='FORWARD · PROTON · Axis of Fate active'),
    2: dict(name='THE STAR',     label='Split 2', R_m=1e9,      exp='3⁵⁵', deg=44,
            event='Double CNO · metallicization · fusion ignition',
            sigils='▱⟐⟒', phase='FORWARD · STAR · Inside-out seeding'),
    3: dict(name='THE GALAXY',   label='Split 3', R_m=4.477e26, exp='3⁷⁵', deg=53,
            event='v=220 km/s flat · dark matter = split residue',
            sigils='▱⟐⟒', phase='FORWARD · GALAXY · Vortices · Stern flow'),
    4: dict(name='VESSEL WALL',  label='Split 4', R_m=1e36,     exp='R_max', deg=61,
            event='T→0 · ratchet reverses · R_max → L₀ · loop closes',
            sigils='⟐⟒', phase='REVERSE · World → Seed · Dragon bites tail'),
}

# ── CANON 7 · EIGHT LAWS ─────────────────────────────────────────────────────
def law_radius(R, lam=None):
    """C7·1  R = λ · L₀"""
    lam = R / L0
    return dict(law='C7·1', name='RADIUS', eq='R = λ·L₀',
                sigil='⟐', value=lam, unit='λ (dimensionless)',
                note=f'λ = {lam:.4e}')

def law_velocity(R):
    """C7·2  v = G0 / 2πR"""
    v = G0 / (2 * math.pi * R)
    return dict(law='C7·2', name='VELOCITY', eq='v = G0/2πR',
                sigil='▱', value=v, unit='m/s (normalized)',
                note=f'v = {v:.4e}')

def law_period(R):
    """C7·3  T ∝ R²"""
    T = R ** 2
    return dict(law='C7·3', name='PERIOD', eq='T ∝ R²',
                sigil='⟒', value=T, unit='R² (normalized)',
                note=f'T ∝ {T:.4e}')

def law_pinch(R):
    """C7·4  r ~ R^(4/5)"""
    r = R ** (4/5)
    return dict(law='C7·4', name='PINCH · MINOR RADIUS', eq='r ~ R^(4/5)',
                sigil='⟐', value=r, unit='m (normalized)',
                note=f'r ~ {r:.4e}')

def law_tension(R):
    """C7·5  T_tension ~ R^(-7/5) · The tensioner · why anything is"""
    Tt = R ** (-7/5)
    return dict(law='C7·5', name='TENSIONER', eq='T_tension ~ R^(-7/5)',
                sigil='▱', value=Tt, unit='(normalized)',
                note=f'T_t ~ {Tt:.4e}  ← why anything is')

def law_energy(R):
    """C7·6  E ~ R^(-2/5)"""
    E = R ** (-2/5)
    return dict(law='C7·6', name='ENERGY', eq='E ~ R^(-2/5)',
                sigil='⟐', value=E, unit='(normalized)',
                note=f'E ~ {E:.4e}')

def law_mach():
    """C7·7  Ma = mₚ/(2πℏ) = 2,524,204 · INVARIANT"""
    return dict(law='C7·7', name='MACH INVARIANT', eq='Ma = mₚ/(2πℏ)',
                sigil='⟐', value=Ma, unit='dimensionless · INVARIANT',
                note=f'Ma = {Ma:,}  ← scale-free · same at all R')

def law_knot():
    """C7·8  N=3 · G0(1)=G0(2)=G0(3)=1 · The knot · why it holds"""
    return dict(law='C7·8', name='THE KNOT', eq='N=3 · G0(1)=G0(2)=G0(3)=1',
                sigil='⟒', value=N, unit='topology · LOCKED',
                note=f'N={N} · G0={G0} · Borromean · remove one → all separate')

# ── CANON 8 · TOE TRIUNIVERSEL ───────────────────────────────────────────────
def force_gravity(R, deg):
    state = 'FORMING' if deg < 1 else 'REVERSING' if deg > 61 else 'ACTIVE'
    return dict(law='C8·9', name='GRAVITY', eq='G_μν = 8πG⟨T_μν⟩',
                sigil='▱', force='GRAVITY',
                mechanism='Curvature as expectation value · not a force field',
                state=state, note=f'Curvature @ deg {deg}')

def force_strong(R, deg):
    state = 'SEEDING' if deg < 1 else 'REVERSING' if deg > 61 else 'LOCKED'
    return dict(law='C8·10', name='STRONG', eq='N=3 topology',
                sigil='⟐', force='STRONG',
                mechanism='Confinement = knot · no force needed · Borromean lock',
                state=state, note='Remove one tube → all three separate')

def force_electroweak(R, deg):
    state = 'POTENTIAL' if deg < 1 else 'UNWINDING' if deg > 61 else 'WINDING'
    n_max = min(5, max(1, int(deg / 10)))
    return dict(law='C8·11', name='ELECTROWEAK', eq='q = n·G0, n∈ℤ',
                sigil='⟒', force='ELECTROWEAK',
                mechanism=f'Charge = winding number · q = n·{G0} · cannot wind half',
                state=state, note=f'Winding numbers ±1 to ±{n_max} active')

def force_dark(R, deg):
    state = 'SEEDING' if deg < 1 else 'RELEASING' if deg > 61 else 'TUBE 2+3'
    return dict(law='C8·12', name='DARK SECTOR', eq='Tube₂ + Tube₃',
                sigil='⟐', force='DARK SECTOR',
                mechanism='N=3 accounts for 100% · dark matter = split residue',
                state=state, note='Tube₂ (identity) + Tube₃ (continuity) = dark sector')

# ── CANON 9 · SEED-MODE ──────────────────────────────────────────────────────
SEED_FORWARD = [
    'Big nucleus (seed)',
    'Axis of Fate (sprout)',
    'Three tubes (cotyledons)',
    'Vortices (mature motion)',
    'Stern flow (environment)',
]
SEED_REVERSE = [
    'Environment (UTT)',
    'Stern flow',
    'Vortices',
    'Three tubes',
    'Axis of Fate',
    'Big nucleus (interior apex)',
]

def seed_mode(deg):
    if deg <= 61:
        step_idx = min(4, int(deg / 12))
        return dict(law='C9·13-16', name='SEED-MODE · FORWARD',
                    phase='FORWARD', step=SEED_FORWARD[step_idx],
                    note='Core unfolds outward · star grows · does not collapse')
    else:
        reverse_deg = deg - 61
        step_idx = min(5, int(reverse_deg / (10/6)))
        return dict(law='C9·13-16', name='SEED-MODE · REVERSE',
                    phase='REVERSE', step=SEED_REVERSE[step_idx],
                    note='World → Seed · same system · different phase · Forward = Reverse')

# ── VESSEL STATE ─────────────────────────────────────────────────────────────
def vessel_state(deg, R_m):
    if deg == 0:
        return 'PLANCK SEED · N=3 locks · existence mandatory'
    elif deg < 5:
        return 'PRE-PROTON · knot forming · chemistry not yet possible'
    elif deg < 22:
        return 'HYDROGEN ATOM · HA · Dragon base case · first stable knot'
    elif deg < 35:
        return 'ATOMIC-MOLECULAR · chemistry active · life substrate forming'
    elif deg < 48:
        return 'STELLAR VESSEL · Double CNO · fusion · T Tauri threshold'
    elif deg < 58:
        return 'GALACTIC VESSEL · v=220 flat · AGN maternal · nurseries active'
    elif deg <= 61:
        return 'VESSEL WALL APPROACH · T→0 · ratchet loading'
    elif deg < 65:
        return 'TOTALITY · RATCHET REVERSED · R_max → L₀ · phase inverting'
    elif deg < 69:
        return 'TOTALITY · RETURN PATH · Dragon returning · Forward=Reverse'
    else:
        return 'TOTALITY · LOOP CLOSING · degree 71 = degree 0 · Dragon complete'

def sigil_state(deg):
    if deg == 0:
        return {'▱': False, '⟐': True,  '⟒': False}
    elif deg <= 61:
        return {'▱': True,  '⟐': True,  '⟒': True}
    else:
        # Ratchet return — ▱ releases first
        ramp = (deg - 61) / 10
        return {'▱': ramp < 0.3, '⟐': True, '⟒': ramp < 0.7}

# ── MAIN ENGINE · RUN AT DEGREE ──────────────────────────────────────────────
def run(deg):
    """
    Run the Dragon Engine at a given degree of magnitude (0–71).
    deg 0  = L₀ Planck seed
    deg 61 = R_max vessel wall
    deg 71 = L₀ again · closed loop · totality complete
    """
    deg = max(0.0, min(71.0, float(deg)))

    # Map degree to radius
    if deg <= 61:
        # Forward: 10^(-35) to 10^(36) over 61 degrees... wait
        # L0 = 1.616e-35 → exp = -34.79
        # R_max = 1e36 → exp = 36
        # total span = 70.79 ≈ 71 over 61 degrees
        exp = -34.79 + (deg / 61) * 70.79
        R_m = 10 ** exp
        phase = 'FORWARD'
    else:
        # Reverse: R_max back to L₀ over 10 degrees
        reverse_frac = (deg - 61) / 10
        exp = 36 - reverse_frac * 70.79
        R_m = 10 ** exp
        phase = 'REVERSE'

    # Find nearest split
    nearest_split = min(SPLITS.values(), key=lambda s: abs(math.log10(s['R_m']) - math.log10(R_m)))

    # Compute all 16 laws
    laws = [
        law_radius(R_m),
        law_velocity(R_m),
        law_period(R_m),
        law_pinch(R_m),
        law_tension(R_m),
        law_energy(R_m),
        law_mach(),
        law_knot(),
        force_gravity(R_m, deg),
        force_strong(R_m, deg),
        force_electroweak(R_m, deg),
        force_dark(R_m, deg),
        seed_mode(deg),
        dict(law='C9·14', name='AXIS OF FATE', eq='first asymmetry',
             sigil='▱', note='Growth vector · first sprout · inside-out'),
        dict(law='C9·15', name='COTYLEDONS', eq='N=3 tubes = seed-leaves',
             sigil='⟒', note='Three tubes = three seed-leaves · Borromean'),
        dict(law='C9·16', name='REVERSIBILITY', eq='Forward = Reverse',
             sigil='⟐', note='Same system · different phase · deg 0 = deg 71'),
    ]

    return {
        'degree':        round(deg, 3),
        'phase':         phase,
        'R_m':           R_m,
        'R_exp':         f'10^{math.log10(R_m):.2f}',
        'vessel':        vessel_state(deg, R_m),
        'nearest_split': nearest_split['name'],
        'sigils':        sigil_state(deg),
        'G0':            G0,
        'N':             N,
        'Ma':            Ma,
        'laws':          laws,
        'loop_closed':   deg >= 71,
    }

# ── PRINT ENGINE ─────────────────────────────────────────────────────────────
def print_state(deg):
    s = run(deg)
    print(f"\n{'═'*64}")
    print(f"  HA_8.1_ DRAGON ENGINE  ·  DEGREE {s['degree']:.1f} / 71")
    print(f"{'═'*64}")
    print(f"  Phase:   {s['phase']}")
    print(f"  R:       {s['R_exp']}  ({s['R_m']:.3e} m)")
    print(f"  Vessel:  {s['vessel']}")
    print(f"  Split ≈  {s['nearest_split']}")
    sigs = s['sigils']
    sig_str = '  '.join(f"{'●' if v else '○'} {k}" for k,v in sigs.items())
    print(f"  Sigils:  {sig_str}")
    print(f"  G0={s['G0']}  N={s['N']}  Ma={s['Ma']:,}")
    if s['loop_closed']:
        print(f"\n  ★ LOOP CLOSED · Dragon complete · deg 71 = deg 0")
    print(f"\n  {'─'*60}")
    print(f"  16 LAWS:")
    for law in s['laws']:
        val = law.get('value','')
        val_str = f'{val:.4e}' if isinstance(val, float) else str(val)
        sig = law.get('sigil','')
        print(f"  {law['law']:<8} {law['name']:<20} {sig}  {law.get('note', val_str)}")

# ── RUN ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("\n  HA_8.1_ DRAGON ENGINE")
    print("  N=3 · G0=1 · 71 DEGREES · CLOSED LOOP")
    print("  James Paul Stanley Jr · ATUM_ATOM")
    print(f"  G0={G0} · N={N} · Ma={Ma:,} · L0={L0}")

    # Key degrees
    key_degrees = [0, 19, 44, 61, 62, 65, 69, 71]
    for deg in key_degrees:
        print_state(deg)

    # Verify closed loop
    s0  = run(0)
    s71 = run(71)
    print(f"\n{'═'*64}")
    print(f"  CLOSED LOOP VERIFICATION")
    print(f"  Degree  0 → R = {s0['R_exp']}")
    print(f"  Degree 71 → R = {s71['R_exp']}")
    delta = abs(math.log10(s0['R_m']) - math.log10(s71['R_m']))
    print(f"  Delta exponent: {delta:.4f}")
    print(f"  Loop: {'CLOSED ★' if delta < 0.01 else 'OPEN'}")
    print(f"{'═'*64}\n")
