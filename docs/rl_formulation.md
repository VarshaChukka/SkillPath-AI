# Reinforcement-Learning Formulation

## State

The environment observation contains current proficiency, target-job proficiency, remaining deficit,
and normalized time/cost/assessment/completion values. Each skill is represented in [0, 1].

## Action

An action selects one course from the 60-course catalog. Action selection is masked for completed
courses, unsatisfied prerequisites, insufficient time, and insufficient cost.

## Transition

For eligible courses, the course simulation increases only indexed skills by the audited course
effect and caps values at 1.0. Remaining duration and cost are reduced. All course outcomes are
simulated learning effects, not measured learner outcomes.

## Reward

The configurable reward is:

`reward = alpha * normalized_gap_reduction + beta * job_relevance + gamma * assessment_improvement
- delta * normalized_learning_time - lambda * normalized_course_cost - penalties`

Invalid actions receive a configurable penalty. Repeated and prerequisite-invalid actions are
masked; terminal reward can include a configurable goal bonus. The formulation avoids rewarding
irrelevant skill increases because gap reduction is computed only for missing target proficiency.
