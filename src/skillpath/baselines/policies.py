"""Random, greedy, content-based, and existing-agent baseline adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from skillpath.agents.dqn import DQNAgent
from skillpath.agents.tabular_q import TabularQAgent
from skillpath.environment.learning_env import LearningPathEnv


class CoursePolicy(ABC):
    """A policy over valid course actions."""

    name: str

    @abstractmethod
    def select(self, env: LearningPathEnv) -> int:
        """Select a valid action, or -1 when none is available."""
        raise NotImplementedError


class RandomValidCoursePolicy(CoursePolicy):
    name = "random_valid"

    def __init__(self, seed: int = 42) -> None:
        self.rng = np.random.default_rng(seed)

    def select(self, env: LearningPathEnv) -> int:
        valid = np.flatnonzero(env.action_masks())
        return int(self.rng.choice(valid)) if valid.size else -1


class GreedyGapReductionPolicy(CoursePolicy):
    name = "greedy_gap_reduction"

    def select(self, env: LearningPathEnv) -> int:
        valid = np.flatnonzero(env.action_masks())
        if not valid.size:
            return -1

        before = np.maximum(env.target - env.state, 0.0)
        best_action = int(valid[0])
        best_reduction = -np.inf
        for action in valid:
            after_state = env.state.copy()
            course = env.courses[int(action)]
            for skill_id, effect in zip(course.skill_ids, course.improvements):
                if 0 <= skill_id < len(after_state):
                    after_state[skill_id] = min(1.0, after_state[skill_id] + effect)
            after = np.maximum(env.target - after_state, 0.0)
            reduction = float(before.sum() - after.sum())
            if reduction > best_reduction:
                best_reduction = reduction
                best_action = int(action)
        return best_action


class ContentBasedPolicy(CoursePolicy):
    name = "content_based"

    def select(self, env: LearningPathEnv) -> int:
        valid = np.flatnonzero(env.action_masks())
        if not valid.size:
            return -1

        deficits = np.maximum(env.target - env.state, 0.0)
        best_action = int(valid[0])
        best_score = -np.inf
        for action in valid:
            course = env.courses[int(action)]
            score = sum(
                float(deficits[skill_id] * effect)
                for skill_id, effect in zip(course.skill_ids, course.improvements)
                if 0 <= skill_id < len(deficits)
            )
            if score > best_score:
                best_score = score
                best_action = int(action)
        return best_action


class TabularQPolicy(CoursePolicy):
    name = "tabular_q"

    def __init__(self, agent: TabularQAgent) -> None:
        self.agent = agent

    def select(self, env: LearningPathEnv) -> int:
        return self.agent.choose_action(env._observation(), env.action_masks())


class DQNPolicy(CoursePolicy):
    name = "dqn"

    def __init__(self, agent: DQNAgent) -> None:
        self.agent = agent

    def select(self, env: LearningPathEnv) -> int:
        return self.agent.select_action(env._observation(), env.action_masks())
