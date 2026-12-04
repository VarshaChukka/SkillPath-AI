"""Validated NetworkX graph for skill and course prerequisites."""

from __future__ import annotations

import networkx as nx


class SkillKnowledgeGraph:
    """A directed graph containing skills and course prerequisite edges."""

    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()

    def add_prerequisite(self, prerequisite: str, skill: str, justified_by: str) -> None:
        self.graph.add_node(prerequisite, kind="skill")
        self.graph.add_node(skill, kind="skill")
        self.graph.add_edge(prerequisite, skill, relationship="prerequisite", source=justified_by)

    def validate(self) -> None:
        cycles = list(nx.simple_cycles(self.graph))
        if cycles:
            raise ValueError(f"Prerequisite cycles detected: {cycles[:5]}")

    def topological_order(self) -> list[str]:
        self.validate()
        return list(nx.topological_sort(self.graph))
