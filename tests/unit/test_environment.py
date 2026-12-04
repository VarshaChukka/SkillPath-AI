import numpy as np

from skillpath.environment.learning_env import CourseEffect, LearningPathEnv


def test_invalid_and_repeated_actions_are_masked():
    courses = [
        CourseEffect(1, "Python", (0,), (0.5,), 10),
        CourseEffect(2, "SQL", (1,), (0.4,), 10, prerequisites=(0,)),
    ]
    env = LearningPathEnv(target=np.array([1.0, 1.0]), course_effects=courses, max_steps=4)
    env.reset(options={"initial": np.array([0.0, 0.0])})
    assert env.action_masks().tolist() == [True, False]

    _, _, _, _, info = env.step(1)
    assert info["invalid_action"]

    _, _, _, _, info = env.step(0)
    assert not info["invalid_action"]
    assert bool(env.action_masks()[0]) is False


def test_invalid_action_receives_configured_penalty():
    courses = [CourseEffect(1, "Python", (0,), (0.5,), 10)]
    env = LearningPathEnv(
        target=np.array([1.0]),
        course_effects=courses,
        max_steps=4,
        reward_config={"invalid_penalty": 2.5},
    )
    env.reset(options={"initial": np.array([0.0])})

    _, reward, _, _, info = env.step(99)
    assert info["invalid_action"]
    assert reward == -2.5


def test_goal_completion_adds_configured_bonus():
    courses = [CourseEffect(1, "Python", (0,), (1.0,), 10)]
    env = LearningPathEnv(
        target=np.array([1.0]),
        course_effects=courses,
        max_steps=4,
        reward_config={"goal_bonus": 3.0},
    )
    env.reset(options={"initial": np.array([0.0])})

    _, reward, terminated, _, info = env.step(0)
    assert terminated
    assert info["gap"] == 0.0
    assert reward > 3.0


def test_irrelevant_completed_target_skill_has_no_gap_reduction_reward():
    courses = [CourseEffect(1, "SQL", (1,), (0.5,), 10)]
    env = LearningPathEnv(
        target=np.array([1.0, 0.0]),
        course_effects=courses,
        max_steps=4,
        reward_config={"alpha": 1.0, "beta": 0.0, "delta": 0.0, "lambda": 0.0},
    )
    env.reset(options={"initial": np.array([0.0, 0.0])})

    _, reward, terminated, _, info = env.step(0)
    assert not terminated
    assert info["gap_reduction"] == 0.0
    assert reward == 0.0


def test_assessment_update_is_observable_and_affects_reward_component():
    courses = [CourseEffect(1, "Python", (0,), (0.5,), 10)]
    env = LearningPathEnv(
        target=np.array([1.0]),
        course_effects=courses,
        max_steps=4,
        reward_config={
            "alpha": 0.0,
            "beta": 0.0,
            "gamma": 1.0,
            "delta": 0.0,
            "lambda": 0.0,
        },
    )
    env.reset(options={"initial": np.array([0.0])})

    improvement = env.update_assessment(0.8)
    assert improvement == 0.8
    assert env.assessment_history[-1]["score"] == 0.8

    _, reward, _, _, _ = env.step(0)
    assert reward == 0.8
