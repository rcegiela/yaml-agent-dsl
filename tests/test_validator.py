from pathlib import Path

from yaml_agent_dsl.validator import SpecValidator, load_yaml


def test_example_validates():
    grammar = Path("grammars/key_hierarchy.ebnf")
    spec = load_yaml("examples/interview.yaml")
    SpecValidator.from_file(grammar).validate(spec)
