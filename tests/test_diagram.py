from yaml_agent_dsl.diagram import generate_mermaid
from yaml_agent_dsl.loader import load_spec


def test_diagram_hides_low_level_steps():
    spec = load_spec("examples/interview.yaml")
    diagram = generate_mermaid(spec)

    assert "flowchart TD" in diagram
    assert "Agent: interviewer" in diagram
    assert "Flow: create_interview" in diagram
    assert "Loop x2" in diagram
    assert "Run:" not in diagram
    assert "append" not in diagram.lower()
    assert "return" not in diagram.lower()
