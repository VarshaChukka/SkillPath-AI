"""Application catalog and deterministic learning planner, separate from research data."""
from skillpath.data.taxonomy import normalize_skill_name


def catalog(bundle):
    # One coherent study module per skill; planning assumptions, not measured effects.
    return [{"course_id": 1001+i, "course_name": f"{name.replace('_', ' ').title()} foundations and practice", "skills": [normalize_skill_name(name)], "duration_hours": 12, "cost": 0, "expected_gain": .25} for i,name in enumerate(bundle.skill_columns)]


def plan(bundle, role, proficiency, hours=200, completed=()):
    rows = bundle.jobs.loc[bundle.jobs.role_name == role]
    if rows.empty:
        raise KeyError(role)
    target = rows.iloc[0]
    proficiency = {normalize_skill_name(k): v for k, v in proficiency.items()}
    choices = []
    for name, course in zip(bundle.skill_columns, catalog(bundle)):
        skill = course['skills'][0]
        deficit = max(0, float(target[name])-float(proficiency.get(skill,0)))
        if deficit and course['course_id'] not in completed:
            choices.append({**course, 'expected_skill_reduction': min(deficit,.25), 'why_selected': f'Addresses a remaining {skill.replace("_"," ")} gap. Gain and duration are planning estimates.'})
    return sorted(choices,key=lambda c:-c['expected_skill_reduction'])[:max(0,int(hours//12))]
