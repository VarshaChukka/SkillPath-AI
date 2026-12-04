"""Gymnasium-compatible sequential course-selection environment."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

gymnasium: Any
spaces: Any

try:
    import gymnasium
    from gymnasium import spaces
except ImportError:  # Keep core environment usable in minimal installations.
    gymnasium = None
    spaces = None

from skillpath.assessment.skill_gap import skill_deficits


@dataclass(frozen=True)
class CourseEffect:
    """A course and its simulated skill effects."""

    course_id: int
    name: str
    skill_ids: tuple[int, ...]
    improvements: tuple[float, ...]
    duration_hours: float = 1.0
    cost: float = 0.0
    prerequisites: tuple[int, ...] = ()


class LearningPathEnv:
    """Select courses while preventing repeats and prerequisite violations."""

    metadata: dict[str, list[str]] = {"render_modes": []}

    def __init__(
        self,
        target: np.ndarray,
        course_effects: Sequence[CourseEffect],
        max_steps: int = 12,
        time_budget: float = 200.0,
        cost_budget: float | None = None,
        seed: int = 42,
        reward_config: dict | None = None,
    ) -> None:
        self.target = np.asarray(target, dtype=float)
        self.courses = list(course_effects)
        self.n_skills = len(self.target)
        self.action_space_n = len(self.courses)
        self.max_steps = max_steps
        self.time_budget = time_budget
        self.cost_budget = cost_budget
        self.rng = np.random.default_rng(seed)
        self.reward_config = {
            "alpha": 1.0,
            "beta": 0.1,
            "gamma": 0.2,
            "delta": 0.01,
            "lambda": 0.01,
            "invalid_penalty": 1.0,
            "redundant_penalty": 0.5,
            "goal_bonus": 1.0,
            **(reward_config or {}),
        }

        if gymnasium is not None and spaces is not None:
            self.action_space = spaces.Discrete(self.action_space_n)
            self.observation_space = spaces.Box(
                low=0.0,
                high=1.0,
                shape=(self.n_skills * 3 + 4,),
                dtype=np.float32,
            )

        self.initial = np.zeros(self.n_skills, dtype=float)
        self.reset()

    def reset(self, seed: int | None = None, options: dict | None = None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        options = options or {}
        self.initial = np.asarray(options.get("initial", np.zeros(self.n_skills)), dtype=float)
        self.initial = np.clip(self.initial, 0.0, 1.0)
        self.state = self.initial.copy()
        self.step_count = 0
        self.remaining_time = float(options.get("time_budget", self.time_budget))
        self.remaining_cost = float(options.get("cost_budget", self.cost_budget or 1e9))
        self.completed: set[int] = set()
        self.assessment_score = float(options.get("assessment_score", 0.0))
        self.previous_assessment_score = float(options.get("previous_assessment_score", self.assessment_score))
        self.assessment_history: list[dict] = list(options.get("assessment_history", []))
        return self._observation(), {"seed": seed}

    def update_assessment(self, score: float, assessment_id: str = "assessment") -> float:
        """Record actual assessment feedback and return the before/after improvement."""
        score = float(score)
        if score < 0.0 or score > 1.0:
            raise ValueError("Assessment score must be within [0, 1]")
        previous = float(self.assessment_score)
        improvement = score - previous
        self.previous_assessment_score = previous
        self.assessment_score = score
        self.assessment_history.append(
            {
                "assessment_id": assessment_id,
                "previous": previous,
                "score": score,
                "improvement": improvement,
            }
        )
        return improvement

    def _observation(self) -> np.ndarray:
        deficits = skill_deficits(self.state, self.target)
        return np.concatenate(
            [
                self.state,
                self.target,
                deficits,
                np.array(
                    [
                        self.remaining_time / max(self.time_budget, 1e-9),
                        self.remaining_cost / max(float(self.cost_budget or 1e9), 1e-9),
                        self.assessment_score,
                        len(self.completed) / max(self.action_space_n, 1),
                    ],
                    dtype=float,
                ),
            ]
        ).astype(np.float32)

    def action_masks(self) -> np.ndarray:
        """Return valid, not-yet-completed actions that satisfy prerequisites and budgets."""
        mask = np.ones(self.action_space_n, dtype=bool)
        for i, course in enumerate(self.courses):
            if i in self.completed:
                mask[i] = False
            if any(p not in self.completed for p in course.prerequisites):
                mask[i] = False
            if course.duration_hours > self.remaining_time:
                mask[i] = False
            if course.cost > self.remaining_cost:
                mask[i] = False
        return mask

    def step(self, action: int):
        action = int(action)
        before_gap = float(skill_deficits(self.state, self.target).sum())
        valid = 0 <= action < self.action_space_n and bool(self.action_masks()[action])

        if not valid:
            reward = -float(self.reward_config["invalid_penalty"])
            self.step_count += 1
            terminated = False
            truncated = self.step_count >= self.max_steps
            return (
                self._observation(),
                reward,
                terminated,
                truncated,
                {
                    "invalid_action": True,
                    "prerequisite_violation": 0 <= action < self.action_space_n
                    and any(p not in self.completed for p in self.courses[action].prerequisites),
                    "gap": before_gap,
                },
            )

        course = self.courses[action]
        for skill_id, effect in zip(course.skill_ids, course.improvements):
            if 0 <= skill_id < self.n_skills:
                self.state[skill_id] = min(1.0, self.state[skill_id] + effect)

        self.completed.add(action)
        self.remaining_time -= course.duration_hours
        self.remaining_cost -= course.cost
        self.step_count += 1

        after_gap = float(skill_deficits(self.state, self.target).sum())
        gap_reduction = max(before_gap - after_gap, 0.0)
        normalized_gap_reduction = gap_reduction / max(before_gap, 1e-9)
        job_relevance = sum(
            min(effect, max(self.target[s] - self.initial[s], 0.0))
            for s, effect in zip(course.skill_ids, course.improvements)
        )
        assessment_improvement = float(self.assessment_score - self.previous_assessment_score)

        cfg = self.reward_config
        reward = (
            cfg["alpha"] * normalized_gap_reduction
            + cfg["beta"] * job_relevance
            + cfg["gamma"] * assessment_improvement
            - cfg["delta"] * (course.duration_hours / max(self.time_budget, 1e-9))
            - cfg["lambda"] * (course.cost / max(float(self.cost_budget or 1.0), 1e-9))
        )

        terminated = after_gap <= 1e-9
        if terminated:
            reward += cfg["goal_bonus"]
        truncated = self.step_count >= self.max_steps
        return (
            self._observation(),
            float(reward),
            terminated,
            truncated,
            {
                "gap": after_gap,
                "gap_reduction": gap_reduction,
                "course_id": course.course_id,
                "invalid_action": False,
                "prerequisite_violation": False,
                "repeated_action": False,
            },
        )
