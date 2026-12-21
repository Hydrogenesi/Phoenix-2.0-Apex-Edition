"""
cold_fold.primitives
Core mathematical primitives for the Cold Fold Framework:
  - CodexState: Encapsulates the manifold state (point, seam axes, phase angle, winding).
  - OriginOperator: Implements the Cold Fold arrest map phi: R^3 -> R^2,
    Jacobian rank-drop verification at O=(0,0,0), and covering-space phase transitions.
"""

from dataclasses import dataclass, field
import numpy as np


@dataclass
class CodexState:
    """State vector on the Cold Fold manifold and universal cover R -> S^1."""
    position: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=float))
    a: float = 1.5e16
    b: float = 1.0e16
    theta: float = 0.5 * np.pi  # Default arrest angle pi/2
    delta_p: float = 1.2e-4

    def __post_init__(self) -> None:
        self.position = np.asarray(self.position, dtype=float)
        if self.a <= 0 or self.b <= 0 or self.a < self.b:
            raise ValueError("Elliptic constraint requires a >= b > 0.")

    @property
    def c(self) -> float:
        """Half focal distance c = sqrt(a^2 - b^2)."""
        return float(np.sqrt(self.a**2 - self.b**2))

    @property
    def eccentricity(self) -> float:
        """Structural eccentricity e = c / a."""
        return self.c / self.a

    @property
    def circle_projection(self) -> complex:
        """Covering map projection p(theta) = exp(i * theta) in S^1."""
        return complex(np.exp(1j * self.theta))


class OriginOperator:
    """
    Cold Fold Origin Operator at the three-plane intersection P_1 n P_2 n P_3 = {O}.
    Evaluates the scale-normalized fold map phi: R^3 -> R^2, its Jacobian dphi,
    Hessian curvature tensor H, and renormalization fixed-point action.
    """

    def __init__(self, a: float = 1.5e16, b: float = 1.0e16) -> None:
        if a <= 0 or b <= 0 or a < b:
            raise ValueError("Elliptic constraint requires a >= b > 0.")
        self.a = float(a)
        self.b = float(b)

    def fold_map(self, point: np.ndarray) -> np.ndarray:
        """Scale-normalized fold map phi: R^3 -> R^2."""
        x, y, z = np.asarray(point, dtype=float)
        a, b = self.a, self.b
        return np.array([
            a * ((x / a) ** 2 + (y / b) ** 2 - (z / a) ** 2),
            a * ((x / a) * (y / b) - (z / a) ** 3),
        ], dtype=float)

    def jacobian(self, point: np.ndarray) -> np.ndarray:
        """2x3 dimensionless Jacobian matrix dphi(point)."""
        x, y, z = np.asarray(point, dtype=float)
        a, b = self.a, self.b
        return np.array([
            [2.0 * x / a, 2.0 * a * y / (b**2), -2.0 * z / a],
            [y / b,       x / b,                -3.0 * (z**2) / (a**2)],
        ], dtype=float)

    def rank_at(self, point: np.ndarray, tol: float = 1e-10) -> int:
        """Numerical rank of dphi at the given point."""
        return int(np.linalg.matrix_rank(self.jacobian(point), tol=tol))

    def is_cold_arrest(self, point: np.ndarray, tol: float = 1e-10) -> bool:
        """True if the differential dphi drops rank (< 2) at point."""
        return self.rank_at(point, tol=tol) < 2

    def apply(self, state: CodexState, scale_factor: float = 0.5) -> CodexState:
        """Renormalization / secretion map R(Sigma) -> N_i preserving eccentricity e and theta=pi/2."""
        return CodexState(
            position=self.fold_map(state.position),
            a=state.a * scale_factor,
            b=state.b * scale_factor,
            theta=state.theta,
            delta_p=state.delta_p,
        )