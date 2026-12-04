from pathlib import Path

import numpy as np

from skillpath.agents.dqn import DQNAgent, ReplayBuffer


def test_dqn_action_selection_respects_mask():
    agent = DQNAgent(state_size=8, action_count=4, seed=17, epsilon=1.0)
    action = agent.select_action(
        np.zeros(8, dtype=np.float32),
        np.array([False, True, False, False]),
    )
    assert action == 1


def test_dqn_replay_buffer_and_safe_checkpoint(tmp_path: Path):
    agent = DQNAgent(state_size=8, action_count=3, seed=23)
    replay = ReplayBuffer(capacity=20, seed=23)
    state = np.zeros(8, dtype=np.float32)
    mask = np.array([True, True, False])
    replay.add(state, 1, 0.5, state, False, mask)
    agent.replay = replay

    checkpoint = tmp_path / "dqn.pt"
    agent.save(checkpoint, state_size=8)
    loaded = DQNAgent.load(checkpoint, state_size=8)
    assert loaded.action_count == 3
    assert len(loaded.replay) == 0
