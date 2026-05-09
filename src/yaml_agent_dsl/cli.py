"""Command-line interface for yaml-agent-dsl."""

from __future__ import annotations

import argparse
import dataclasses
import json
from pathlib import Path
import sys
from typing import Any

from yaml_agent_dsl.diagram import generate_mermaid
from yaml_agent_dsl.env_utils import load_dotenv_if_available
from yaml_agent_dsl.execution import OpenAISdkTranslator
from yaml_agent_dsl.grammar_ast import ast_to_dict, transpile_spec
from yaml_agent_dsl.grammar_parser import parse_key_grammar
from yaml_agent_dsl.interpreter import Interpreter
from yaml_agent_dsl.loader import load_spec
from yaml_agent_dsl.logging_utils import configure_logging
from yaml_agent_dsl.validator import SpecValidator


DEFAULT_GRAMMAR_PATH = Path(__file__).resolve().parents[2] / "grammars" / "key_hierarchy.ebnf"


def _format_diagram_for_file(diagram: str, output_path: Path) -> str:
    if output_path.suffix.lower() == ".md":
        return f"```mermaid\n{diagram.rstrip()}\n```\n"
    return diagram


def main() -> None:
    load_dotenv_if_available()
    parser = argparse.ArgumentParser(description="Validate, run, and diagram YAML Agent DSL specs")
    parser.add_argument("spec", help="Path to YAML DSL file")
    parser.add_argument("--grammar", default=str(DEFAULT_GRAMMAR_PATH), help="Path to key hierarchy EBNF grammar")
    parser.add_argument("--flow", default=None, help="Flow to execute")
    parser.add_argument("--input", default="{}", help="JSON object passed as flow input")
    parser.add_argument("--diagram", action="store_true", help="Print a high-level Mermaid diagram and exit")
    parser.add_argument("--diagram-out", default=None, help="Write Mermaid diagram to a .md or .mmd file")
    parser.add_argument(
        "--dump-transpiled",
        action="store_true",
        help="Dump grammar AST, domain AST, and execution model JSON files and exit",
    )
    parser.add_argument(
        "--dump-transpiled-out",
        default=None,
        help="Dump target (directory or base .json filename) for transpiled outputs",
    )
    parser.add_argument("--result-json-out", default=None, help="Write final flow result to this JSON file")
    parser.add_argument(
        "--suppress-result-stdout",
        action="store_true",
        help="Do not print final flow result JSON to stdout",
    )
    parser.add_argument("--output-file", default=None, help="Write command output to this file")
    parser.add_argument("--log-file", default=None, help="Write JSON runtime logs to this file")
    parser.add_argument("--log-level", default="ERROR")
    args = parser.parse_args()

    output_path = Path(args.output_file) if args.output_file else None

    def emit_output(text: str) -> None:
        print(text)
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with output_path.open("a", encoding="utf-8") as f:
                f.write(text)
                if not text.endswith("\n"):
                    f.write("\n")

    logger = configure_logging(args.log_level, args.log_file)
    spec = load_spec(args.spec)
    validator = SpecValidator.from_file(args.grammar)
    validator.validate(spec)
    transpiled = transpile_spec(spec)
    emit_output("validation: ok")

    if args.dump_transpiled or args.dump_transpiled_out:
        grammar_rules = parse_key_grammar(Path(args.grammar).read_text(encoding="utf-8"))
        grammar_ast_payload = {
            "rules": {name: _to_jsonable(rule) for name, rule in grammar_rules.items()}
        }
        domain_ast_payload = ast_to_dict(transpiled)
        execution_model_payload = OpenAISdkTranslator(transpiled).build_execution_model_dict()

        grammar_path, domain_path, execution_path = _resolve_dump_paths(args.dump_transpiled_out)
        grammar_path.parent.mkdir(parents=True, exist_ok=True)
        domain_path.parent.mkdir(parents=True, exist_ok=True)
        execution_path.parent.mkdir(parents=True, exist_ok=True)

        grammar_path.write_text(json.dumps(grammar_ast_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        domain_path.write_text(json.dumps(domain_ast_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        execution_path.write_text(
            json.dumps(execution_model_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        emit_output(f"grammar ast written: {grammar_path}")
        emit_output(f"domain ast written: {domain_path}")
        emit_output(f"execution model written: {execution_path}")
        return

    if args.diagram or args.diagram_out:
        diagram = generate_mermaid(spec)
        if args.diagram_out:
            diagram_path = Path(args.diagram_out)
            diagram_path.write_text(_format_diagram_for_file(diagram, diagram_path), encoding="utf-8")
            emit_output(f"diagram written: {args.diagram_out}")
        else:
            emit_output(diagram)
        return

    if args.flow:
        input_data = json.loads(args.input)
        try:
            result = Interpreter(transpiled, logger=logger).run_flow(args.flow, input_data=input_data)
        except Exception as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
        if args.result_json_out:
            result_path = Path(args.result_json_out)
            result_path.parent.mkdir(parents=True, exist_ok=True)
            result_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            emit_output(f"result written: {args.result_json_out}")
        if not args.suppress_result_stdout:
            emit_output(json.dumps(result, indent=2, ensure_ascii=False))

def _resolve_dump_paths(dump_target: str | None) -> tuple[Path, Path, Path]:
    if dump_target:
        base = Path(dump_target)
    else:
        base = Path("./temp/transpiled")

    if base.suffix.lower() == ".json":
        output_dir = base.parent if str(base.parent) else Path(".")
        stem = base.stem
    elif base.suffix:
        output_dir = base.parent if str(base.parent) else Path(".")
        stem = base.name
    else:
        output_dir = base
        stem = "transpiled"

    return (
        output_dir / f"{stem}_grammar_ast.json",
        output_dir / f"{stem}_domain_ast.json",
        output_dir / f"{stem}_execution_model.json",
    )


def _to_jsonable(value: Any) -> Any:
    if dataclasses.is_dataclass(value):
        return {key: _to_jsonable(val) for key, val in dataclasses.asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): _to_jsonable(val) for key, val in value.items()}
    if isinstance(value, tuple):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    return value


if __name__ == "__main__":
    main()
