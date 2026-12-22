# SPDX-License-Identifier: MIT
"""Optional GOAP search. Return an inert proposal for Novo to validate."""
from core.orchestration.model import Route


def search_goap(facts, goals, skills, limit):
    from goapauto import Action, FunctionActionProvider, Planner

    # Keep arbitrary fact labels out of the external model's attribute namespace.
    labels = set(facts) | set(goals)
    for skill in skills:
        labels.update(skill.needs | skill.produces)
    ids = {label: f"fact_{i}" for i, label in enumerate(sorted(labels))}

    def encode(values):
        return {ids[v]: True for v in sorted(values)}

    def provide(state, _goal):
        return [Action(name=s.name, preconditions=encode(s.needs), effects=encode(s.produces),
                       cost=s.cost) for s in skills
                if not all(state.get(ids[k], False) for k in s.produces)]

    planner = Planner(providers=[FunctionActionProvider(provide)],
                      max_iterations=limit, verbose=False)
    plan = planner.generate_plan(encode(facts), encode(goals)).plan
    count = planner.stats.nodes_expanded
    return Route(None if plan is None else tuple(plan), count,
                 limited=plan is None and count >= limit)
