"""Safe, reproducible tabular Q-learning baseline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import numpy as np


class TabularQAgent:
    """Tabular Q-learning with epsilon decay and action masking."""

    def __init__(
        self,
        action_count: int,
        alpha: float = 0.2,
        gamma: float = 0.95,
        epsilon: float = 0.2,
        epsilon_decay: float = 0.995,
        epsilon_min: float = 0.02,
        seed: int = 42,
        bins: int = 5,
    ) -> None:
        self.action_count = action_count
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min
        self.rng = np.random.default_rng(seed)
        self.bins = bins
        self.q: dict[tuple[int, ...], np.ndarray] = {}

    def state_key(self, state: Iterable[float]) -> tuple[int, ...]:
        values = np.asarray(list(state), dtype=float)
        bins = np.floor(np.clip(values, 0.0, 1.0) * self.bins).astype(int)
        bins = np.clip(bins, 0, self.bins - 1)
        return tuple(bins.tolist())

    def choose_action(self, state: Iterable[float], action_mask: np.ndarray) -> int:
        valid = np.flatnonzero(np.asarray(action_mask, dtype=bool))
        if valid.size == 0:
            return -1
        if self.rng.random() < self.epsilon:
            return int(self.rng.choice(valid))
        key = self.state_key(state)
        values = self.q.get(key)
        if values is None:
            return int(valid[0])
        masked = np.where(action_mask, values, -np.inf)
        return int(np.argmax(masked))

    def update(
        self,
        state: Iterable[float],
        action: int,
        reward: float,
        next_state: Iterable[float],
        action_mask: np.ndarray,
        terminated: bool,
    ) -> None:
        key = self.state_key(state)
        next_key = self.state_key(next_state)
        values = self.q.setdefault(key, np.zeros(self.action_count, dtype=float))
        next_values = self.q.setdefault(next_key, np.zeros(self.action_count, dtype=float))
        next_valid = np.where(action_mask, next_values, -np.inf)
        best_next = 0.0 if terminated or not np.any(action_mask) else float(np.max(next_valid))
        td_target = reward if terminated else reward + self.gamma * best_next
        values[action] += self.alpha * (td_target - values[action])

    def decay_epsilon(self) -> None:
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def save(self, path: Path, seed: int) -> None:
        payload = {
            "format": "skillpath_tabular_q_v1",
            "seed": seed,
            "bins": self.bins,
            "action_count": self.action_count,
            "epsilon": self.epsilon,
            "alpha": self.alpha,
            "gamma": self.gamma,
            "q_values": {json.dumps(list(key)): values.tolist() for key, values in self.q.items()},
        }
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "TabularQAgent":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("format") != "skillpath_tabular_q_v1":
            raise ValueError("Unsupported or unversioned Q-table format")
        agent = cls(
            action_count=int(payload["action_count"]),
            alpha=float(payload["alpha"]),
            gamma=float(payload["gamma"]),
            epsilon=float(payload["epsilon"]),
            bins=int(payload["bins"]),
            seed=int(payload["seed"]),
        )
        for raw_key, raw_values in payload["q_values"].items():
            key = tuple(int(v) for v in json.loads(raw_key))
            values = np.asarray(raw_values, dtype=float)
            if values.shape != (agent.action_count,):
                raise ValueError("Invalid Q-table action vector shape")
            agent.q[key] = values
        return agent
