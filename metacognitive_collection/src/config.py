from dataclasses import asdict, dataclass

SOURCES = ("A", "B", "C", "D")
CAUSES = ("nominal", "world_change", "fault_A", "fault_B", "fault_C", "fault_D", "unresolved")
METHODS = ("raw", "aggregate", "attributed", "prose", "shuffled", "fixed", "bed", "bed_cost", "proposed")
REGIMES = ("stable", "world_change", "drift", "false_reports")


@dataclass(frozen=True)
class Scenario:
    horizon: int = 64
    belief_period: int = 4
    support_floor: float = 0.02
    reopening_max: float = 0.4
    tick_scale: int = 10
    energy: float = 96.0
    bandwidth: float = 96.0
    active: float = 4.0
    budget_scale: float = 1.0
    missing: float = 0.0
    jitter: int = 0
    diagnostic_dependence: float = 0.0
    repeated: bool = False
    unrepresented: bool = False
    noise_only: bool = False
    half_life: float = 8.0
    diagnostic_weight: float = 1.0
    diagnostic_floor: float = 0.1
    gate_threshold: float = 0.1
    pseudocount: float = 1.0
    history_limit: int = 16
    per_source_memory: int = 4
    exploration: float = 0.0
    remove_noise_centering: bool = False
    remove_age_decay: bool = False

    def to_dict(self):
        return asdict(self)
