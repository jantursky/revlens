from datetime import date
from pathlib import Path

from fakes import CoverageReranker, WordEmbedder
from langgraph.graph import END, START, StateGraph

from revlens.index import build_index
from revlens.langgraph_adapter import RevlensState, answer_node
from revlens.matching import Matcher
from revlens.units import Quantity


def test_the_node_answers_inside_a_graph_with_a_verified_citation(corpus: Path) -> None:
    folder = corpus / "easy/pdf"
    matcher = Matcher(WordEmbedder(), CoverageReranker(), min_score=0.7)
    graph = StateGraph(RevlensState)
    graph.add_node("revlens", answer_node(build_index(folder), folder, matcher))
    graph.add_edge(START, "revlens")
    graph.add_edge("revlens", END)

    state = graph.compile().invoke(
        {
            "question": "What is the tightening torque of the cylinder head bolts?",
            "model": "VH-200",
            "serial": 1000,
            "date": date(2026, 3, 1),
        }
    )

    assert state["answer"].quantity == Quantity(52, "Nm")
