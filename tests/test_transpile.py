from yaml_agent_dsl.ebnf_transpiler import transpile_ebnf_to_lark
from yaml_agent_dsl.grammar_ast import ast_to_dict, transpile_spec
from yaml_agent_dsl.loader import load_spec


def test_ebnf_transpiles_optionals_and_repetition():
    grammar = """
    root = item, [optional], {repeat};
    """
    lark_grammar = transpile_ebnf_to_lark(grammar)
    assert "root: item (optional)? (repeat)*" in lark_grammar


def test_spec_transpiles_to_ir():
    spec = load_spec("examples/interview.yaml")
    transpiled = transpile_spec(spec)
    data = ast_to_dict(transpiled)
    assert data["flows"]["create_interview"]["steps"]
    assert data["agents"]["interviewer"]["model"] == "gpt-5.5"
