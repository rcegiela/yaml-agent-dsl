"""Runner for the interview-improvement DSL pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from yaml_agent_dsl.interpreter import Interpreter
from yaml_agent_dsl.loader import load_spec
from yaml_agent_dsl.logging_utils import configure_logging, get_stdout_token_totals


def _extract_assessment_scores(assessment: Any) -> dict[str, int]:
    if not isinstance(assessment, dict):
        return {}
    scores: dict[str, int] = {}
    for dimension, payload in assessment.items():
        if isinstance(payload, dict):
            score = payload.get("score")
            if isinstance(score, int):
                scores[dimension] = score
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description="Run interview-improvement agent flow.")
    parser.add_argument("--topic", default="AI consciousness", help="Interview topic.")
    parser.add_argument("--iterations", type=int, default=3, help="Number of improve iterations to run.")
    parser.add_argument("--output-dir", default="./temp", help="Directory to save improved YAML files.")
    parser.add_argument("--result-json-out", default=None, help="Optional path to write final result JSON.")
    parser.add_argument("--log-level", default="INFO", help="Log level.")
    parser.add_argument("--log-file", default=None, help="Optional log file path.")
    args = parser.parse_args()
    if args.iterations < 1:
        raise SystemExit("--iterations must be >= 1")

    logger = configure_logging(level=args.log_level, log_file=args.log_file)
    spec_path = Path(__file__).resolve().parent / "improvement_flow.yaml"
    spec = load_spec(spec_path)
    interpreter = Interpreter(spec, logger=logger)

    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)
    current_main_yaml: str | None = None
    current_prompts_yaml: str | None = None
    current_schemas_yaml: str | None = None
    iteration_summaries: list[dict[str, Any]] = []

    for iteration in range(1, args.iterations + 1):
        iteration_dir = output_root / f"iteration_{iteration:02d}"
        iteration_dir.mkdir(parents=True, exist_ok=True)
        flow_input: dict[str, Any] = {
            "topic": args.topic,
            "output_dir": str(iteration_dir),
            "main_yaml": current_main_yaml,
            "prompts_yaml": current_prompts_yaml,
            "schemas_yaml": current_schemas_yaml,
        }

        result: Any = interpreter.run_flow("improve_interview_yaml", input_data=flow_input)
        if not isinstance(result, dict):
            raise TypeError("Expected improve_interview_yaml to return an object")

        interview_article = str(result.get("interview_article", ""))
        assessment = result.get("assessment", {})
        recommendations = result.get("recommendations", [])
        update_summary = str(result.get("update_summary", ""))
        assessment_scores = _extract_assessment_scores(assessment)

        (iteration_dir / "interview.md").write_text(
            interview_article if interview_article.endswith("\n") else f"{interview_article}\n",
            encoding="utf-8",
        )
        (iteration_dir / "assessment_recommendations.json").write_text(
            json.dumps(
                {
                    "assessment": assessment,
                    "recommendations": recommendations,
                    "update_summary": update_summary,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        (iteration_dir / "iteration_result.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        current_main_yaml = result.get("main_yaml")
        current_prompts_yaml = result.get("prompts_yaml")
        current_schemas_yaml = result.get("schemas_yaml")
        if not isinstance(current_main_yaml, str) or not isinstance(current_prompts_yaml, str) or not isinstance(current_schemas_yaml, str):
            raise TypeError("Iteration result is missing improved YAML content for chaining")

        iteration_summaries.append(
            {
                "iteration": iteration,
                "directory": str(iteration_dir),
                "written_paths": result.get("written_paths", []),
                "interview_path": str(iteration_dir / "interview.md"),
                "assessment_path": str(iteration_dir / "assessment_recommendations.json"),
                "iteration_result_path": str(iteration_dir / "iteration_result.json"),
                "assessment_scores": assessment_scores,
                "update_summary": update_summary,
            }
        )

    total_input_tokens, total_output_tokens = get_stdout_token_totals(logger)
    final_result = {
        "topic": args.topic,
        "iterations": args.iterations,
        "runs": iteration_summaries,
        "final_output_dir": str(output_root / f"iteration_{args.iterations:02d}"),
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
    }

    if args.result_json_out:
        out = Path(args.result_json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(final_result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"result written: {args.result_json_out}")


if __name__ == "__main__":
    main()
