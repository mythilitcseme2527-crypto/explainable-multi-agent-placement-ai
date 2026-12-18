import time
from typing import Any, Callable, Dict, Optional
from sqlalchemy.orm import Session
from app.models.entities import AgentExecutionLog


def run_logged_agent_step(
    db: Session,
    trace_id: str,
    agent_name: str,
    step_order: int,
    student_id: Optional[int],
    assessment_result_id: Optional[int],
    input_summary: Dict[str, Any],
    fn: Callable[[], Dict[str, Any]],
) -> Dict[str, Any]:
    """Execute an agent step and record a traceable AgentExecutionLog row."""
    start = time.perf_counter()
    log = AgentExecutionLog(
        trace_id=trace_id,
        student_id=student_id,
        assessment_result_id=assessment_result_id,
        agent_name=agent_name,
        step_order=step_order,
        status="started",
        input_summary=input_summary,
        output_summary={},
    )
    db.add(log)
    db.flush()

    try:
        result = fn()
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        log.status = "completed"
        log.output_summary = _compact_summary(result)
        log.duration_ms = elapsed_ms
        db.flush()
        return result
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        log.status = "failed"
        log.error_message = str(exc)
        log.duration_ms = elapsed_ms
        db.flush()
        raise


def _compact_summary(data: Dict[str, Any]) -> Dict[str, Any]:
    """Keep agent logs concise and JSON-serializable."""
    compact: Dict[str, Any] = {}
    for k, v in data.items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            compact[k] = v
        elif isinstance(v, list):
            compact[k] = v[:6] if len(v) > 6 else v
        elif isinstance(v, dict):
            compact[k] = {
                dk: dv
                for dk, dv in list(v.items())[:8]
                if isinstance(dv, (str, int, float, bool, list, dict)) or dv is None
            }
    return compact
