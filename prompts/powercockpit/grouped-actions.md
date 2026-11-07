# BKC grouped action implementation

Use `$bkc-powercockpit-reference`. Read the current pipeline/action contract and
the map's administration evidence. Implement the requested action once, usable
from an individual node, a saved group/query selection, CLI/API and a pipeline
where those entrypoints already exist.

Resolve and record stable target IDs at dispatch, input values and credential
references. Keep work on configured workers and report per-target stage/progress,
exit status, validation result, facts and a short aggregate comparison. Preserve
raw output behind the summary. Choose bounded concurrency for target resources.
A mixed-target run must not report blanket success; retry selected failures
without losing earlier receipts or rerunning completed destructive operations.

Use disposable fixtures for acceptance: two successes, one timeout/failure,
selector membership changing after dispatch, and a retry retaining history.
Avoid speculative runtime/UI rewrites beyond the requested action. State any
entrypoints that remain unimplemented rather than implying parity.
