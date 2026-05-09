"""JSON logging helpers for the DSL runtime."""

from __future__ import annotations

import json
import logging
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "event"):
            payload["event"] = getattr(record, "event")
        if hasattr(record, "data"):
            payload["data"] = getattr(record, "data")
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


class StepFormatter(logging.Formatter):
    """Concise formatter for stdout step-progress logging."""

    def __init__(self) -> None:
        super().__init__()
        self._started_monotonic = time.perf_counter()
        self._last_monotonic = self._started_monotonic
        self._flow_depth = 0
        self._total_input_tokens = 0
        self._total_output_tokens = 0

    def format(self, record: logging.LogRecord) -> str:
        current = time.perf_counter()
        elapsed_seconds = self._trunc_centiseconds(current - self._started_monotonic)
        duration_seconds = self._trunc_centiseconds(current - self._last_monotonic)
        self._last_monotonic = current
        event = getattr(record, "event", record.getMessage())
        data = getattr(record, "data", {})
        parts = [f"e:{self._format_seconds(elapsed_seconds)}", f"d:{self._format_seconds(duration_seconds)}", event]
        if event == "flow_start":
            self._flow_depth += 1
        for key in ("flow", "agent", "tool", "step_id", "iteration", "selected"):
            if isinstance(data, dict) and key in data:
                parts.append(f"{key}={data[key]}")
        if event == "agent_end" and isinstance(data, dict):
            in_tok = data.get("input_tokens")
            out_tok = data.get("output_tokens")
            in_repr = in_tok if isinstance(in_tok, int) else "?"
            out_repr = out_tok if isinstance(out_tok, int) else "?"
            if isinstance(in_tok, int):
                self._total_input_tokens += in_tok
            if isinstance(out_tok, int):
                self._total_output_tokens += out_tok
            parts.append(f"i:{in_repr}/o:{out_repr}")
        if event == "flow_end":
            if self._flow_depth > 0:
                self._flow_depth -= 1
            if self._flow_depth == 0:
                parts.append(f"total tokens i:{self._total_input_tokens}/o:{self._total_output_tokens}")
        return " ".join(parts)

    @staticmethod
    def _trunc_centiseconds(value: float) -> float:
        return math.trunc(value * 100) / 100

    @staticmethod
    def _format_seconds(value: float) -> str:
        return f"{value:.2f}s"


def configure_logging(level: str = "INFO", log_file: str | None = None) -> logging.Logger:
    logger = logging.getLogger("yaml_agent_dsl")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(StepFormatter())
    logger.addHandler(stream_handler)
    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(path, encoding="utf-8")
        file_handler.setFormatter(JsonFormatter())
        logger.addHandler(file_handler)
    logger.propagate = False
    return logger


def get_stdout_token_totals(logger: logging.Logger) -> tuple[int, int]:
    for handler in logger.handlers:
        formatter = getattr(handler, "formatter", None)
        if isinstance(formatter, StepFormatter):
            return formatter._total_input_tokens, formatter._total_output_tokens
    return 0, 0


def log_event(logger: logging.Logger, event: str, **data: Any) -> None:
    level = _event_level(event)
    logger.log(level, event, extra={"event": event, "data": data})


def _event_level(event: str) -> int:
    if event == "structured_output_invalid":
        return logging.ERROR
    if event in {"set", "append", "structured_output_valid"}:
        return logging.DEBUG
    return logging.INFO
