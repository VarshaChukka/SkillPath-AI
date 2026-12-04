"""Deterministic roadmaps for valid, prerequisite-constrained recommendations."""

from __future__ import annotations

import numpy as np

from skillpath.agents.dqn import DQNAgent
from skillpath.environment.learning_env import CourseEffect, LearningPathEnv


def greedy_learning_path(
    target: np.ndarray,
    initial: np.ndarray,
    courses: list[CourseEffect],
    skill_names: tuple[str, ...],
    max_steps: int = 12,
) -> list[dict]:
    """Return an explainable greedy roadmap; independent of RL policy inference."""
    env = LearningPathEnv(target=target, course_effects=courses, max_steps=max_steps)
    env.reset(options={"initial": initial})
    roadmap: list[dict] = []

    for _ in range(max_steps):
        mask = env.action_masks()
        if not mask.any():
            break
        before = env.state.copy()
        candidates: list[tuple[float, int]] = []
        for action, course in enumerate(courses):
            if not mask[action]:
                continue
            after = before.copy()
            for skill_id, effect in zip(course.skill_ids, course.improvements):
                if 0 <= skill_id < len(after):
                    after[skill_id] = min(1.0, after[skill_id] + effect)
            from skillpath.assessment.skill_gap import skill_deficits

            reduction = float(skill_deficits(before, target).sum() - skill_deficits(after, target).sum())
            candidates.append((reduction, action))

        if not candidates:
            break
        reduction, action = max(candidates, key=lambda item: (item[0], -item[1]))
        course = courses[action]
        _, reward, terminated, truncated, info = env.step(action)
        addressed = [skill_names[skill_id] for skill_id in course.skill_ids if 0 <= skill_id < len(skill_names)]
        roadmap.append(
            {
                "course_id": course.course_id,
                "course_name": course.name,
                "skills": addressed,
                "duration_hours": course.duration_hours,
                "cost": course.cost,
                "expected_skill_reduction": round(reduction, 6),
                "why_selected": "Reduces the largest weighted current deficit among prerequisite-valid courses.",
                "reward": reward,
            }
        )
        if terminated or truncated:
            break
    return roadmap


def dqn_learning_path(
    target: np.ndarray,
    initial: np.ndarray,
    courses: list[CourseEffect],
    skill_names: tuple[str, ...],
    checkpoint: DQNAgent,
    max_steps: int = 12,
) -> list[dict]:
    """Generate a roadmap using a loaded trained DQN checkpoint."""
    env = LearningPathEnv(target=target, course_effects=courses, max_steps=max_steps)
    env.reset(options={"initial": initial})
    agent = checkpoint
    agent.epsilon = 0.0
    roadmap: list[dict] = []

    for _ in range(max_steps):
        action = agent.select_action(env._observation(), env.action_masks())
        if action < 0:
            break
        course = courses[action]
        before = env.state.copy()
        _, _, terminated, truncated, _ = env.step(action)
        from skillpath.assessment.skill_gap import skill_deficits

        reduction = float(
            skill_deficits(before, target).sum()
            - skill_deficits(env.state, target).sum()
        )
        roadmap.append(
            {
                "course_id": course.course_id,
                "course_name": course.name,
                "skills": [
                    skill_names[skill_id]
                    for skill_id in course.skill_ids
                    if 0 <= skill_id < len(skill_names)
                ],
                "duration_hours": course.duration_hours,
                "cost": course.cost,
                "expected_skill_reduction": round(reduction, 6),
                "why_selected": "Selected by the trained DQN policy from its masked valid-action Q-values.",
            }
        )
        if terminated or truncated:
            break
    return roadmap
