import numpy as np

from skillpath.baselines.policies import (
    ContentBasedPolicy,
    GreedyGapReductionPolicy,
    RandomValidCoursePolicy,
)
from skillpath.environment.learning_env import CourseEffect, LearningPathEnv


def test_all_baselines_return_masked_unique_actions():
    courses = [
        CourseEffect(1, "Python", (0,), (0.5,), 10),
        CourseEffect(2, "SQL", (1,), (0.4,), 10),
    ]
    env = LearningPathEnv(
        target=np.array([1.0, 1.0]),
        course_effects=courses,
        max_steps=2,
    )
    for policy in (
        RandomValidCoursePolicy(seed=4),
        GreedyGapReductionPolicy(),
        ContentBasedPolicy(),
    ):
        env.reset(options={"initial": np.array([0.0, 0.0])})
        action = policy.select(env)
        assert env.action_masks()[action]

        _, _, _, _, _ = env.step(action)
        next_action = policy.select(env)
        assert next_action == -1 or next_action != action
