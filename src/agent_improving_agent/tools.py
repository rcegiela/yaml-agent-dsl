"""Python tools used by the interview-improvement DSL flow."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from yaml_agent_dsl.expression import has_template_expressions, validate_template
from yaml_agent_dsl.interpreter import Interpreter
from yaml_agent_dsl.loader import load_spec
from yaml_agent_dsl.validator import SpecValidator


REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "examples"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "temp"

BASE_MAIN_YAML = EXAMPLES_DIR / "interview_planned_finish.yaml"
BASE_PROMPTS_YAML = EXAMPLES_DIR / "interview_planned_finish_prompts.yaml"
BASE_SCHEMAS_YAML = EXAMPLES_DIR / "interview_planned_finish_schemas.yaml"
KEY_GRAMMAR_PATH = REPO_ROOT / "grammars" / "key_hierarchy.ebnf"


def _resolve_yaml_bundle(args: dict[str, Any]) -> tuple[str, str, str]:
    main_yaml = args.get("main_yaml")
    prompts_yaml = args.get("prompts_yaml")
    schemas_yaml = args.get("schemas_yaml")
    if isinstance(main_yaml, str) and isinstance(prompts_yaml, str) and isinstance(schemas_yaml, str):
        return main_yaml, prompts_yaml, schemas_yaml
    return (
        BASE_MAIN_YAML.read_text(encoding="utf-8"),
        BASE_PROMPTS_YAML.read_text(encoding="utf-8"),
        BASE_SCHEMAS_YAML.read_text(encoding="utf-8"),
    )


def _load_spec_from_bundle(main_yaml: str, prompts_yaml: str, schemas_yaml: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="agent_improving_agent_") as tmp_dir:
        bundle_dir = Path(tmp_dir)
        main_path = bundle_dir / "interview_planned_finish.yaml"
        prompts_path = bundle_dir / "interview_planned_finish_prompts.yaml"
        schemas_path = bundle_dir / "interview_planned_finish_schemas.yaml"
        main_path.write_text(main_yaml if main_yaml.endswith("\n") else f"{main_yaml}\n", encoding="utf-8")
        prompts_path.write_text(prompts_yaml if prompts_yaml.endswith("\n") else f"{prompts_yaml}\n", encoding="utf-8")
        schemas_path.write_text(schemas_yaml if schemas_yaml.endswith("\n") else f"{schemas_yaml}\n", encoding="utf-8")
        return load_spec(main_path)


def _validate_inline_templates(node: Any) -> None:
    if isinstance(node, str):
        if has_template_expressions(node):
            validate_template(node)
        return
    if isinstance(node, list):
        for item in node:
            _validate_inline_templates(item)
        return
    if isinstance(node, dict):
        for item in node.values():
            _validate_inline_templates(item)


def run_baseline_interview(args: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Run the baseline interview flow and return interview + source YAML content."""
    del context  # Not used currently.
    topic = str(args.get("topic") or "AI consciousness")
    main_yaml, prompts_yaml, schemas_yaml = _resolve_yaml_bundle(args)
    spec = _load_spec_from_bundle(main_yaml, prompts_yaml, schemas_yaml)
    result = Interpreter(spec).run_flow("create_interview", input_data={"topic": topic})
    interview_article = result if isinstance(result, str) else str(result)
    return {
        "topic": topic,
        "interview_article": interview_article,
        "main_yaml": main_yaml,
        "prompts_yaml": prompts_yaml,
        "schemas_yaml": schemas_yaml,
    }


def validate_yaml_bundle(args: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Validate a generated YAML bundle and return correctness status."""
    del context  # Not used currently.
    try:
        main_yaml = str(args.get("main_yaml") or "")
        prompts_yaml = str(args.get("prompts_yaml") or "")
        schemas_yaml = str(args.get("schemas_yaml") or "")
        spec = _load_spec_from_bundle(main_yaml, prompts_yaml, schemas_yaml)
        SpecValidator.from_file(KEY_GRAMMAR_PATH).validate(spec)
        _validate_inline_templates(spec)
        return {"is_valid": True, "errors": []}
    except Exception as exc:
        return {"is_valid": False, "errors": [str(exc)]}


def write_updated_yamls(args: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Write updated YAMLs to the output directory and return their paths."""
    del context  # Not used currently.
    output_dir_raw = args.get("output_dir")
    if isinstance(output_dir_raw, str) and output_dir_raw.strip():
        output_dir = Path(output_dir_raw.strip())
        if not output_dir.is_absolute():
            output_dir = (REPO_ROOT / output_dir).resolve()
    else:
        output_dir = DEFAULT_OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    files_to_write = {
        "interview_planned_finish.improved.yaml": str(args.get("main_yaml") or ""),
        "interview_planned_finish_prompts.improved.yaml": str(args.get("prompts_yaml") or ""),
        "interview_planned_finish_schemas.improved.yaml": str(args.get("schemas_yaml") or ""),
    }
    written_paths: list[str] = []
    for filename, content in files_to_write.items():
        path = output_dir / filename
        if content and not content.endswith("\n"):
            content = f"{content}\n"
        path.write_text(content, encoding="utf-8")
        written_paths.append(str(path))

    return {"written_paths": written_paths}
