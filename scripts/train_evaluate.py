"""Reproducible training and held-out evaluation for SkillPath policies."""

from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skillpath.agents.dqn import DQNAgent
from skillpath.agents.tabular_q import TabularQAgent
from skillpath.baselines.policies import (
    ContentBasedPolicy,
    GreedyGapReductionPolicy,
    RandomValidCoursePolicy,
)
from skillpath.data.loader import load_dataset_bundle
from skillpath.data.taxonomy import normalize_skill_name
from skillpath.environment.learning_env import CourseEffect, LearningPathEnv

SEEDS = (7, 21)
TRAIN_EPISODES = 300
DQN_TRAIN_STEPS = 300


def build_courses(bundle) -> list[CourseEffect]:
    courses = []
    for row in bundle.courses.itertuples(index=False):
        skill_ids = tuple(
            next(
                i
                for i, name in enumerate(bundle.skill_columns)
                if normalize_skill_name(name) == skill_id
            )
            for skill_id in row.skill_ids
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


def role_targets(bundle, learner_rows) -> np.ndarray:
    return np.vstack(
        [
            bundle.jobs.loc[bundle.jobs["role_name"] == role_name]
            .iloc[0][list(bundle.skill_columns)]
            .to_numpy(dtype=float)
            for role_name in learner_rows["target_role"].tolist()
        ]
    )


def run_episode(env: LearningPathEnv, select_action) -> dict:
    observation, _ = env.reset(options={"initial": env.initial.copy(), "time_budget": 200.0})
    initial_gap = float(np.maximum(env.target - env.initial, 0.0).sum())
    reward_total = 0.0
    duration = 0.0
    used: list[int] = []
    repeated = 0
    prerequisite_violations = 0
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
        reward_total += float(reward)
        prerequisite_violations += int(info.get("prerequisite_violation", False))
        if terminated or truncated:
            break
    final_gap = float(np.maximum(env.target - env.state, 0.0).sum())
    reduction = initial_gap - final_gap
    return {
        "initial_gap": initial_gap,
        "final_gap": final_gap,
        "percentage_reduction": 100.0 * reduction / initial_gap if initial_gap > 0 else 100.0,
        "cumulative_reward": reward_total,
        "courses": len(used),
        "duration_hours": duration,
        "course_cost": 0.0,
        "repeated_recommendations": repeated,
        "prerequisite_violations": prerequisite_violations,
        "goal_completion": final_gap <= 1e-9,
    }


def aggregate(name: str, seed: int, episodes: list[dict]) -> dict:
    result = {"algorithm": name, "seed": seed, "episodes": len(episodes)}
    for key in (
        "initial_gap",
        "final_gap",
        "percentage_reduction",
        "cumulative_reward",
        "courses",
        "duration_hours",
        "course_cost",
        "repeated_recommendations",
        "prerequisite_violations",
    ):
        values = np.array([episode[key] for episode in episodes], dtype=float)
        result[f"{key}_mean"] = float(values.mean())
        result[f"{key}_std"] = float(values.std())
    result["goal_completion_rate"] = float(
        np.mean([episode["goal_completion"] for episode in episodes])
    )
    return result


def train_tabular(
    agent: TabularQAgent,
    courses: list[CourseEffect],
    learners: np.ndarray,
    targets: np.ndarray,
    episodes: int,
) -> tuple[list[float], list[float]]:
    rng = np.random.default_rng(agent.rng.integers(2**32))
    rewards: list[float] = []
    gaps: list[float] = []
    for _ in range(episodes):
        index = int(rng.integers(len(learners)))
        env = LearningPathEnv(targets[index], courses, max_steps=12, time_budget=200)
        observation, _ = env.reset(options={"initial": learners[index], "time_budget": 200})
        total = 0.0
        for _ in range(env.max_steps):
            action = agent.choose_action(observation, env.action_masks())
            if action < 0:
                break
            next_observation, reward, terminated, truncated, _ = env.step(action)
            agent.update(
                observation,
                action,
                reward,
                next_observation,
                env.action_masks(),
                terminated,
            )
            total += reward
            observation = next_observation
            if terminated or truncated:
                break
        agent.decay_epsilon()
        rewards.append(float(total))
        gaps.append(float(np.maximum(env.target - env.state, 0.0).sum()))
    return rewards, gaps


def train_dqn(
    agent: DQNAgent,
    courses: list[CourseEffect],
    learners: np.ndarray,
    targets: np.ndarray,
    episodes: int,
    seed: int,
) -> tuple[list[float], list[float]]:
    rng = np.random.default_rng(seed)
    rewards: list[float] = []
    gaps: list[float] = []
    for _ in range(episodes):
        index = int(rng.integers(len(learners)))
        env = LearningPathEnv(targets[index], courses, max_steps=12, time_budget=200)
        observation, _ = env.reset(options={"initial": learners[index], "time_budget": 200})
        total = 0.0
        for _ in range(env.max_steps):
            action = agent.select_action(observation, env.action_masks())
            if action < 0:
                break
            next_observation, reward, terminated, truncated, _ = env.step(action)
            agent.replay.add(
                observation,
                action,
                reward,
                next_observation,
                terminated,
                env.action_masks(),
            )
            agent.train_batch(batch_size=64)
            total += reward
            observation = next_observation
            if terminated or truncated:
                break
        agent.decay_epsilon()
        agent.update_target_network()
        rewards.append(float(total))
        gaps.append(float(np.maximum(env.target - env.state, 0.0).sum()))
    return rewards, gaps


def evaluate(
    name: str,
    seed: int,
    learners: np.ndarray,
    targets: np.ndarray,
    courses: list[CourseEffect],
    policy_factory,
) -> dict:
    episodes = []
    for learner, target in zip(learners, targets):
        env = LearningPathEnv(target, courses, max_steps=12, time_budget=200, seed=seed)
        env.reset(options={"initial": learner, "time_budget": 200})
        episodes.append(run_episode(env, policy_factory(env)))
    return aggregate(name, seed, episodes)


def main() -> None:
    bundle = load_dataset_bundle(ROOT)
    courses = build_courses(bundle)
    rng = np.random.default_rng(2026)
    indices = rng.permutation(len(bundle.learners))
    train_end = int(0.70 * len(indices))
    validation_end = int(0.85 * len(indices))
    train_idx = indices[:train_end]
    validation_idx = indices[train_end:validation_end]
    test_idx = indices[validation_end:]

    learner_columns = list(bundle.skill_columns)
    train_rows = bundle.learners.iloc[train_idx]
    test_rows = bundle.learners.iloc[test_idx]
    train_learners = train_rows[learner_columns].to_numpy(dtype=float)
    test_learners = test_rows[learner_columns].to_numpy(dtype=float)
    train_targets = role_targets(bundle, train_rows)
    test_targets = role_targets(bundle, test_rows)

    results_dir = ROOT / "results"
    checkpoint_dir = ROOT / "checkpoints"
    plot_dir = results_dir / "plots"
    results_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    plot_dir.mkdir(parents=True, exist_ok=True)

    all_results = []
    curves: dict[str, dict[str, list[float]]] = {}
    started = time.perf_counter()
    for seed in SEEDS:
        tabular = TabularQAgent(action_count=len(courses), seed=seed)
        q_rewards, q_gaps = train_tabular(
            tabular,
            courses,
            train_learners,
            train_targets,
            TRAIN_EPISODES,
        )
        tabular.save(checkpoint_dir / f"q_learning_seed_{seed}.json", seed)

        dqn = DQNAgent(
            state_size=len(train_targets[0]) * 3 + 4,
            action_count=len(courses),
            seed=seed,
            buffer_capacity=20_000,
        )
        dqn_rewards, dqn_gaps = train_dqn(
            dqn,
            courses,
            train_learners,
            train_targets,
            DQN_TRAIN_STEPS,
            seed,
        )
        dqn.save(checkpoint_dir / f"dqn_seed_{seed}.pt", state_size=len(train_targets[0]) * 3 + 4)

        policies = (
            ("random_valid", lambda env, seed=seed: RandomValidCoursePolicy(seed).select),
            ("greedy_gap_reduction", lambda env: GreedyGapReductionPolicy().select),
            ("content_based", lambda env: ContentBasedPolicy().select),
            (
                "tabular_q",
                lambda env, tabular=tabular: (
                    lambda inner_env: tabular.choose_action(
                        inner_env._observation(),
                        inner_env.action_masks(),
                    )
                ),
            ),
            (
                "dqn",
                lambda env, dqn=dqn: (
                    lambda inner_env: dqn.select_action(
                        inner_env._observation(),
                        inner_env.action_masks(),
                    )
                ),
            ),
        )
        for name, factory in policies:
            all_results.append(
                evaluate(name, seed, test_learners, test_targets, courses, factory)
            )
        curves[f"q_{seed}"] = {"reward": q_rewards, "gap": q_gaps}
        curves[f"dqn_{seed}"] = {"reward": dqn_rewards, "gap": dqn_gaps}

    elapsed = time.perf_counter() - started
    payload = {
        "experiment": "q_learning_and_dqn_training",
        "seed_values": list(SEEDS),
        "split": {
            "train": len(train_idx),
            "validation": len(validation_idx),
            "test": len(test_idx),
            "method": "fixed_seed_permutation",
        },
        "training": {
            "tabular_q_episodes": TRAIN_EPISODES,
            "dqn_episodes": DQN_TRAIN_STEPS,
            "elapsed_seconds": elapsed,
            "device": "cpu",
        },
        "comparisons": all_results,
        "curves": curves,
        "limitations": [
            "No course costs are present in the supplied catalog.",
            "Prerequisites are not supplied by the catalog and remain an explicit empty relation set.",
            "This is an offline simulated learning environment; assessment outcomes are not real learner outcomes.",
        ],
    }
    (results_dir / "training_evaluation.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )

    with (results_dir / "training_evaluation.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(all_results[0]))
        writer.writeheader()
        writer.writerows(all_results)

    fig, axes = plt.subplots(2, 1, figsize=(10, 8))
    for label, curve in curves.items():
        axes[0].plot(np.convolve(curve["reward"], np.ones(20) / 20, mode="valid"), label=label)
        axes[1].plot(np.convolve(curve["gap"], np.ones(20) / 20, mode="valid"), label=label)
    axes[0].set_title("Training reward (20-episode moving average)")
    axes[0].set_xlabel("Episode")
    axes[0].set_ylabel("Cumulative reward")
    axes[0].legend()
    axes[1].set_title("Training final gap (20-episode moving average)")
    axes[1].set_xlabel("Episode")
    axes[1].set_ylabel("Weighted deficit")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(plot_dir / "training_curves.png", dpi=150)
    plt.close(fig)

    print(json.dumps(payload["training"], indent=2))
    print(f"Evaluation rows: {len(all_results)}")


if __name__ == "__main__":
    main()
