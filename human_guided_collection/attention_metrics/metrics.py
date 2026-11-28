"""CUDA metrics; no policy changes or hidden labels supplied to a policy."""
import torch
from study.common import tensor

METRICS = (
    "reviews", "report_words", "mode_changes", "rejected_reviews",
    "misleading_reviews", "duplicate_sources", "adverse_reports",
    "review_forecast_movement", "operations",
)
METHODS = ("sensor_mixture", "all_review", "fixed_one", "entropy_review",
           "myopic_review", "selective_value")
REFERENCES = ("all_review", "fixed_one", "entropy_review")
DOMAINS = ("synthetic", "semi_native")


def sequence_metrics(actions, results, before, after, words, faithful, states, structures):
    """Inputs are dense batch x 4 histories, with -1 STOP/padding actions."""
    a = tensor(actions, dtype=torch.long)
    r = tensor(results, dtype=torch.long)
    active = a >= 0
    review = a >= 4
    topic = (a - 4).clamp(0, 1)
    word_count = tensor(words).gather(1, topic)
    truthfulness = tensor(faithful, dtype=torch.bool).gather(1, topic)
    state = tensor(states, dtype=torch.long)
    # STOP is terminal, so active pairs are adjacent executed operations.
    switches = active[:, 1:] & active[:, :-1] & (review[:, 1:] != review[:, :-1])
    return dict(
        reviews=review.sum(-1).double(),
        report_words=(word_count * review).sum(-1),
        mode_changes=switches.sum(-1).double(),
        rejected_reviews=((r == 2) & review).sum(-1).double(),
        misleading_reviews=((~truthfulness) & review).sum(-1).double(),
        duplicate_sources=((tensor(structures) >= 2) & (state[:, 0] > 0) &
                           (state[:, 1] > 0)).double(),
        review_forecast_movement=((tensor(after) - tensor(before)).abs() * review).sum(-1),
        operations=active.sum(-1).double(),
    )


def deletion_metrics(probabilities, row_index, states, truth, weights):
    """Remove report conditioning only, leaving the realized history fixed."""
    s = tensor(states, dtype=torch.long)
    i = (s * weights).sum(-1)
    b = tensor(row_index, dtype=torch.long)
    y = tensor(truth)
    p = probabilities[b, i]
    without = i[:, None] - s[:, 4:] * weights[None, 4:]
    p_without = probabilities[b[:, None], without]
    delta = (p - y).square()[:, None] - (p_without - y[:, None]).square()
    read = s[:, 4:] != 0
    return dict(
        adverse_reports=((delta > 1e-12) & read).sum(-1).double(),
        adverse_loss_mass=(delta.clamp_min(0) * read).sum(-1),
    ), p
