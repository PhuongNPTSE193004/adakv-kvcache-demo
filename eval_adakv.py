"""AdaKV KV-cache compression evaluation runner (demo artifact)."""

DEFAULT_CONFIG = {
    "local_window_tokens": 256,
    "low_entropy_retention_ratio": 0.15,
    "diffuse_head_retention_ratio": 0.65,
    "context_length": 65536,
    "batch_size": 16,
    "seed": 42,
}


def compute_retention_budget(head_entropy: float, threshold: float = 1.2) -> float:
    """Allocate per-head KV retention budget based on attention Shannon entropy."""
    if head_entropy <= threshold:
        return DEFAULT_CONFIG["low_entropy_retention_ratio"]
    return DEFAULT_CONFIG["diffuse_head_retention_ratio"]


if __name__ == "__main__":
    print("AdaKV config:", DEFAULT_CONFIG)

# Live state mutation demo 2026-12-09 20:20:05 +07:00

# Live state mutation demo 2026-12-09 21:44:47 +07:00
