import json
from pathlib import Path

import numpy as np

from skillpath.agents.tabular_q import TabularQAgent


def test_action_mask_excludes_invalid_actions():
    agent = TabularQAgent(action_count=3, epsilon=1.0, seed=7)
    action = agent.choose_action([0.1, 0.2], np.array([False, True, False]))
    assert action == 1


def test_safe_checkpoint_round_trip(tmp_path: Path):
    agent = TabularQAgent(action_count=2, seed=11)
    agent.q[(1, 2)] = np.array([0.25, -0.5])
    path = tmp_path / "q.json"
    agent.save(path, seed=11)
    loaded = TabularQAgent.load(path)
    assert np.array_equal(loaded.q[(1, 2)], np.array([0.25, -0.5]))

    payload = json.loads(path.read_text())
    payload["format"] = "unsafe"
    path.write_text(json.dumps(payload))
    try:
        TabularQAgent.load(path)
    except ValueError:
        return
    raise AssertionError("unsupported checkpoint format was accepted")
