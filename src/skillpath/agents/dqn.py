"""Compact Double-DQN implementation for the discrete course-selection environment."""

from __future__ import annotations

import random
from collections import deque
from pathlib import Path
from typing import Deque

import numpy as np
import torch
from torch import nn


class ReplayBuffer:
    """Fixed-size experience replay buffer."""

    def __init__(self, capacity: int = 10_000, seed: int = 42) -> None:
        self.capacity = capacity
        self.items: Deque[tuple[np.ndarray, int, float, np.ndarray, bool, np.ndarray]] = deque(maxlen=capacity)
        self.rng = random.Random(seed)

    def add(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        terminated: bool,
        action_mask: np.ndarray,
    ) -> None:
        self.items.append(
            (
                np.asarray(state, dtype=np.float32),
                int(action),
                float(reward),
                np.asarray(next_state, dtype=np.float32),
                bool(terminated),
                np.asarray(action_mask, dtype=bool),
            )
        )

    def sample(self, batch_size: int) -> list[tuple[np.ndarray, int, float, np.ndarray, bool, np.ndarray]]:
        size = min(batch_size, len(self.items))
        return self.rng.sample(list(self.items), size)

    def __len__(self) -> int:
        return len(self.items)


class DQNNetwork(nn.Module):
    """MLP that estimates Q-values for course actions."""

    def __init__(self, state_size: int, action_count: int, hidden_size: int = 256) -> None:
        super().__init__()
        self.model = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, action_count),
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.model(state)


class DQNAgent:
    """Masked epsilon-greedy DQN with an optional target network."""

    def __init__(
        self,
        state_size: int,
        action_count: int,
        seed: int = 42,
        learning_rate: float = 1e-3,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_min: float = 0.02,
        epsilon_decay: float = 0.995,
        buffer_capacity: int = 10_000,
        device: str | None = None,
    ) -> None:
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        self.action_count = action_count
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.network = DQNNetwork(state_size, action_count).to(self.device)
        self.target_network = DQNNetwork(state_size, action_count).to(self.device)
        self.target_network.load_state_dict(self.network.state_dict())
        self.optimizer = torch.optim.Adam(self.network.parameters(), lr=learning_rate)
        self.replay = ReplayBuffer(buffer_capacity, seed)

    def select_action(self, state: np.ndarray, action_mask: np.ndarray) -> int:
        valid = np.flatnonzero(np.asarray(action_mask, dtype=bool))
        if valid.size == 0:
            return -1
        if random.random() < self.epsilon:
            return int(random.choice(valid.tolist()))

        state_tensor = torch.as_tensor(np.asarray(state, dtype=np.float32), dtype=torch.float32, device=self.device)
        if state_tensor.ndim == 1:
            state_tensor = state_tensor.unsqueeze(0)
        with torch.no_grad():
            q_values = self.network(state_tensor).squeeze(0).cpu().numpy()
        q_values = np.where(action_mask, q_values, -np.inf)
        return int(np.argmax(q_values))

    def decay_epsilon(self) -> None:
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

    def train_batch(self, batch_size: int = 64) -> float | None:
        if len(self.replay) < batch_size:
            return None
        batch = self.replay.sample(batch_size)
        states = torch.as_tensor(np.stack([item[0] for item in batch]), dtype=torch.float32, device=self.device)
        actions = torch.as_tensor([item[1] for item in batch], dtype=torch.long, device=self.device)
        rewards = torch.as_tensor([item[2] for item in batch], dtype=torch.float32, device=self.device)
        next_states = torch.as_tensor(np.stack([item[3] for item in batch]), dtype=torch.float32, device=self.device)
        terminated = torch.as_tensor([item[4] for item in batch], dtype=torch.bool, device=self.device)
        masks = torch.as_tensor(np.stack([item[5] for item in batch]), dtype=torch.bool, device=self.device)

        current = self.network(states).gather(1, actions.view(-1, 1)).squeeze(1)
        with torch.no_grad():
            online_actions = self.network(next_states).masked_fill(~masks, -torch.inf).argmax(dim=1)
            target_q = self.target_network(next_states).gather(1, online_actions.view(-1, 1)).squeeze(1)
            target = rewards + (~terminated).float() * self.gamma * target_q

        loss = nn.functional.smooth_l1_loss(current, target)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.network.parameters(), max_norm=10.0)
        self.optimizer.step()
        return float(loss.item())

    def update_target_network(self) -> None:
        self.target_network.load_state_dict(self.network.state_dict())

    def save(self, path: Path, state_size: int) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "format": "skillpath_dqn_v1",
                "state_size": state_size,
                "action_count": self.action_count,
                "epsilon": self.epsilon,
                "gamma": self.gamma,
                "network_state": self.network.state_dict(),
                "target_network_state": self.target_network.state_dict(),
            },
            path,
        )

    @classmethod
    def load(cls, path: Path, state_size: int) -> "DQNAgent":
        payload = torch.load(path, map_location="cpu", weights_only=True)
        if payload.get("format") != "skillpath_dqn_v1":
            raise ValueError("Unsupported or unversioned DQN checkpoint format")
        if int(payload["state_size"]) != state_size:
            raise ValueError("DQN checkpoint state size does not match environment")
        agent = cls(
            state_size=state_size,
            action_count=int(payload["action_count"]),
            epsilon=float(payload["epsilon"]),
            gamma=float(payload["gamma"]),
        )
        agent.network.load_state_dict(payload["network_state"])
        agent.target_network.load_state_dict(payload["target_network_state"])
        return agent
