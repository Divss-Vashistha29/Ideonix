"""Time budget for one idea run.

Each stage checks the clock before starting a new network batch. Work that has not started
by its cutoff is skipped and returned as a list, so the report can say what was not covered.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, Hashable, Iterable, List, Optional, Tuple

from backend.nlp import config


def safe(fn: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Wrap fn so one failing item returns None instead of stopping its whole batch."""
    def wrapper(item: Any) -> Any:
        try:
            return fn(item)
        except Exception as error:
            print(f"  [budget] {type(error).__name__}: {error}")
            return None
    return wrapper


class RunBudget:
    def __init__(self, total_seconds: Optional[float] = None):
        self.total = float(config.RUN_TIME_BUDGET_SECONDS if total_seconds is None else total_seconds)
        self.start = time.monotonic()
        self.stages: Dict[str, Dict[str, Any]] = {}

    def elapsed(self) -> float:
        return time.monotonic() - self.start

    def open_until(self, cutoff: float) -> bool:
        """True while a new network batch may still start."""
        return self.elapsed() < min(cutoff, self.total)

    def record(self, stage: str, **details: Any) -> None:
        self.stages[stage] = {"elapsed_seconds": round(self.elapsed(), 1), **details}


def run_in_batches(
    items: Iterable[Hashable],
    fn: Callable[[Any], Any],
    budget: RunBudget,
    cutoff: float,
    workers: Optional[int] = None,
) -> Tuple[Dict[Hashable, Any], List[Hashable]]:
    """Run fn over items in parallel batches, keeping input order.
    No new batch starts after the cutoff. Returns (results by item, items that were skipped)."""
    workers = config.PARALLEL_REQUESTS if workers is None else workers
    results: Dict[Hashable, Any] = {}
    pending = list(items)
    wrapped = safe(fn)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while pending and budget.open_until(cutoff):
            batch, pending = pending[:workers], pending[workers:]
            for item, value in zip(batch, pool.map(wrapped, batch)):
                results[item] = value
    return results, pending
