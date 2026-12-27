"""
Quantum Phoenix state machine (quantum_phoenix_punk).

Shared by quantum_phoenix_visualization.py and test_quantum_phoenix.py.
"""

from enum import Enum, auto
from dataclasses import dataclass


class State(Enum):
    MERGE = auto()
    REPLICATE = auto()
    DIVIDE = auto()
    ABSOLUTE_ZERO = auto()
    APEX = auto()


@dataclass
class PhoenixConfig:
    """Configuration and physics constants for the Phoenix engine."""
    merge_to_replicate_stress_max: float = 0.5
    replicate_to_divide_energy_min: float = 0.0
    divide_to_zero_entropy_max: float = 0.1
    energy_min: float = -1.0
    energy_max: float = 2.0
    entropy_min: float = 0.0
    entropy_max: float = 2.0
    allow_apex_escape: bool = False


class Phoenix:
    """Quantum-Thermodynamic State Engine."""
    
    def __init__(self, config: PhoenixConfig = None):
        self.config = config or PhoenixConfig()
        self.state = State.MERGE
        self.step_count = 0
        self.history = [self.state]
    
    def validate_inputs(self, stress_merge: bool, energy: float, entropy: float) -> bool:
        """Validate that inputs are within physical bounds."""
        if not isinstance(stress_merge, bool):
            raise TypeError("stress_merge must be boolean")
        
        if not (self.config.energy_min <= energy <= self.config.energy_max):
            raise ValueError(
                f"energy {energy} out of range "
                f"[{self.config.energy_min}, {self.config.energy_max}]"
            )
        
        if not (self.config.entropy_min <= entropy <= self.config.entropy_max):
            raise ValueError(
                f"entropy {entropy} out of range "
                f"[{self.config.entropy_min}, {self.config.entropy_max}]"
            )
        
        return True
    
    def step(self, stress_merge: bool, energy: float, entropy: float) -> State:
        """Execute one timestep of state evolution."""
        self.validate_inputs(stress_merge, energy, entropy)
        
        previous_state = self.state
        
        if (self.state == State.MERGE and 
            not stress_merge and 
            energy > self.config.replicate_to_divide_energy_min):
            self.state = State.REPLICATE
        
        elif (self.state == State.REPLICATE and 
              energy <= self.config.replicate_to_divide_energy_min):
            self.state = State.DIVIDE
        
        elif (self.state == State.DIVIDE and 
              entropy <= self.config.divide_to_zero_entropy_max):
            self.state = State.ABSOLUTE_ZERO
        
        elif self.state == State.ABSOLUTE_ZERO:
            if not self.config.allow_apex_escape:
                self.state = State.APEX
        
        elif (self.state == State.APEX and 
              self.config.allow_apex_escape and 
              entropy > self.config.divide_to_zero_entropy_max * 2):
            self.state = State.ABSOLUTE_ZERO
        
        self.step_count += 1
        self.history.append(self.state)
        return self.state


