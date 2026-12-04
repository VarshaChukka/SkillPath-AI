"""Run a small reproducible baseline comparison on audited learner profiles."""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skillpath.agents.tabular_q import TabularQAgent
from skillpath.baselines.policies import (
    ContentBasedPolicy,
    GreedyGapReductionPolicy,
    RandomValidCoursePolicy,
    TabularQPolicy,
)
from skillpath.data.loader import load_dataset_bundle
from skillpath.data.taxonomy import normalize_skill_name
from skillpath.environment.learning_env import CourseEffect, LearningPathEnv

SEEDS = (7, 21, 42)


def build_courses(bundle) -> list[CourseEffect]:
    courses: list[CourseEffect] = []
    for row in bundle.courses.itertuples(index=False):
        skill_ids = tuple(
            next(i for i, name in enumerate(bundle.skill_columns) if normalize_skill_name(name) == skill_name)
            for skill_name in row.skill_ids
        )
        courses.append(
            CourseEffect(
                course_id=int(row.course_id),
                name=str(row.course_name),
                skill_ids=skill_ids,
                improvements=tuple(float(value) for value in row.effects),
                duration_hours=float(row.duration_hours),
                cost=0.0,
            )
        )
    return courses


def run_episode(env: LearningPathEnv, select_action) -> dict:
    observation, _ = env.reset(options={"initial": env.initial.copy()})
    initial_gap = float(np.maximum(env.target - env.initial, 0.0).sum())
    cumulative_reward = 0.0
    used: list[int] = []
    repeated = 0
    prerequisite_violations = 0
    duration = 0.0

    for _ in range(env.max_steps):
        action = select_action(env)
        if action < 0:
            break
        if action in used:
            repeated += 1
        used.append(action)
        course = env.courses[action]
        duration += course.duration_hours
        observation, reward, terminated, truncated, info = env.step(action)
        cumulative_reward += reward
        prerequisite_violations += int(info["prerequisite_violation"])
        if terminated or truncated:
            break

    final_gap = float(np.maximum(env.target - env.state, 0.0).sum())
    reduction = initial_gap - final_gap
    percentage = 100.0 * reduction / initial_gap if initial_gap > 0 else 100.0
    return {
        "initial_gap": initial_gap,
        "final_gap": final_gap,
        "percentage_reduction": percentage,
        "cumulative_reward": cumulative_reward,
        "courses": len(used),
        "duration_hours": duration,
        "course_cost": 0.0,
        "repeated_actions": repeated,
        "prerequisite_violations": prerequisite_violations,
        "goal_completion": bool(final_gap <= 1e-9),
    }


def evaluate_policy(
    name: str, learners: np.ndarray, targets: np.ndarray, courses: list[CourseEffect], policy_factory
) -> dict:
    episodes = []
    for learner, target in zip(learners, targets):
        env = LearningPathEnv(target=target, course_effects=courses, max_steps=12, time_budget=200.0, seed=42)
        env.reset(options={"initial": learner, "time_budget": 200.0})
        episodes.append(run_episode(env, policy_factory(env)))

    keys = (
        "initial_gap",
        "final_gap",
        "percentage_reduction",
        "cumulative_reward",
        "courses",
        "duration_hours",
        "course_cost",
        "repeated_actions",
        "prerequisite_violations",
    )
    summary = {"algorithm": name, "episodes": len(episodes)}
    for key in keys:
        values = np.array([episode[key] for episode in episodes], dtype=float)
        summary[f"{key}_mean"] = float(values.mean())
        summary[f"{key}_std"] = float(values.std())
    summary["goal_completion_rate"] = float(np.mean([episode["goal_completion"] for episode in episodes]))
    return summary


def main() -> None:
    bundle = load_dataset_bundle(ROOT)
    courses = build_courses(bundle)
    rng = np.random.default_rng(2025)
    indices = rng.permutation(len(bundle.learners))
    train_end = int(0.70 * len(indices))
    validation_end = int(0.85 * len(indices))
    train_idx = indices[:train_end]
    validation_idx = indices[train_end:validation_end]
    test_idx = indices[validation_end:]

    learner_columns = list(bundle.skill_columns)
    test_learners = bundle.learners.iloc[test_idx][learner_columns].to_numpy(dtype=float)
    test_targets = np.vstack(
        [
            bundle.jobs.loc[bundle.jobs["role_name"] == role_name].iloc[0][learner_columns].to_numpy(dtype=float)
            for role_name in bundle.learners.iloc[test_idx]["target_role"].tolist()
        ]
    )

    summaries = []
    for seed in SEEDS:
        train_learners = bundle.learners.iloc[train_idx][learner_columns].to_numpy(dtype=float)
        train_targets = np.vstack(
            [
                bundle.jobs.loc[bundle.jobs["role_name"] == role_name].iloc[0][learner_columns].to_numpy(dtype=float)
                for role_name in bundle.learners.iloc[train_idx]["target_role"].tolist()
            ]
        )
        tabular = TabularQAgent(action_count=len(courses), seed=seed, bins=5)
        rng = np.random.default_rng(seed)
        for _ in range(20):
            learner_index = int(rng.integers(len(train_learners)))
            env = LearningPathEnv(
                target=train_targets[learner_index],
                course_effects=courses,
                max_steps=12,
                time_budget=200.0,
                seed=seed,
            )
            observation, _ = env.reset(options={"initial": train_learners[learner_index], "time_budget": 200.0})
            for _ in range(env.max_steps):
                action = tabular.choose_action(observation, env.action_masks())
                if action < 0:
                    break
                next_observation, reward, terminated, truncated, _ = env.step(action)
                tabular.update(
                    observation,
                    action,
                    reward,
                    next_observation,
                    env.action_masks(),
                    terminated,
                )
                observation = next_observation
                if terminated or truncated:
                    break
            tabular.decay_epsilon()

        policies = (
            ("random_valid", lambda env, seed=seed: RandomValidCoursePolicy(seed).select),
            ("greedy_gap_reduction", lambda env, seed=seed: GreedyGapReductionPolicy().select),
            ("content_based", lambda env, seed=seed: ContentBasedPolicy().select),
            ("tabular_q", lambda env, tabular=tabular: TabularQPolicy(tabular).select),
        )
        for name, policy_factory in policies:
            summary = evaluate_policy(f"{name}_seed_{seed}", test_learners, test_targets, courses, policy_factory)
            summary["seed"] = seed
            summaries.append(summary)

    random.seed(SEEDS[-1])
    np.random.seed(SEEDS[-1])

    results_dir = ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    csv_path = results_dir / "baseline_smoke_comparison.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)

    payload = {
        "experiment": "smoke_baseline_comparison",
        "seed_values": list(SEEDS),
        "split": {
            "train": len(train_idx),
            "validation": len(validation_idx),
            "test": len(test_idx),
            "method": "fixed_seed_permutation",
        },
        "max_steps": 12,
        "time_budget": 200,
        "course_cost_available": False,
        "prerequisites_available": False,
        "notes": "Small smoke evaluation; not a claim of algorithm superiority.",
        "summaries": summaries,
    }
    json_path = results_dir / "baseline_smoke_comparison.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {csv_path}")
    print(f"Wrote {json_path}")


if __name__ == "__main__":
    main()
