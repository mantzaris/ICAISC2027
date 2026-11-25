from dataclasses import asdict, dataclass

SOURCES = ("A", "B", "C", "D")
CAUSES = ("nominal", "world_change", "fault_A", "fault_B", "fault_C", "fault_D", "unresolved")
METHODS = ("raw", "aggregate", "attributed", "prose", "shuffled", "fixed", "bed", "bed_cost", "bed_soft", "bed_recent", "gate_only", "proposed", "feedback")
ALL_METHODS = METHODS + ("no_reopen", "no_reserve", "fixed_alarm", "no_diagnostic", "no_age", "no_centering", "fb_no_source", "fb_no_common", "fb_shuffled")
REGIMES = ("stable", "world_change", "drift", "false_reports")


@dataclass(frozen=True)
class Scenario:
    horizon: int = 64
    belief_period: int = 4
    support_floor: float = 0.02
    reopening_max: float = 0.4
    fixed_gate: float = 0.2
    bed_half_life: float = 8.0
    feedback_beta: float = 6.0
    feedback_gamma: float = 4.0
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

    def __post_init__(self):
        if not 0 <= self.support_floor < 1 or not 0 <= self.reopening_max <= 1:
            raise ValueError("Invalid support mixture")
        if not 0 < self.diagnostic_floor < 1 or not 0 < self.fixed_gate <= 1 or not 0 <= self.gate_threshold < 1:
            raise ValueError("Invalid gate configuration")
        if min(self.half_life,self.bed_half_life,self.pseudocount,self.tick_scale,self.belief_period)<=0:
            raise ValueError("Time scales and shrinkage must be positive")
        if min(self.energy,self.bandwidth,self.active,self.budget_scale,self.jitter)<0:
            raise ValueError("Resources and delays must be nonnegative")
        if min(self.feedback_beta,self.feedback_gamma)<0:
            raise ValueError("Feedback strengths must be nonnegative")
        if not 0 <= self.missing <= 1 or not 0 <= self.diagnostic_dependence <= 1 or not 0 <= self.exploration <= 1:
            raise ValueError("Invalid probability")

    def to_dict(self):
        return asdict(self)
