# BKC operator workflow parity review

Use `$bkc-powercockpit-reference` and inspect the recovered evidence map.
Review the requested BKC slice against PowerCockpit's node/group operator loop:
discover → inspect → select → act → compare → retain evidence.

First locate the existing implementation and tests. Produce a compact table of
legacy evidence, current BKC behavior, actual gap and smallest useful change.
Separate documented legacy behavior, inferred behavior and proposed BKC choices.
The owner was the original lead QA/product representative; preserve that
operator-centered intent without treating the old media as a complete source tree.

Implement the requested gap using existing typed nodes, group selectors,
reusable actions, worker adapters and pipeline stages. Show what changed and
verify the observable result. Do not start a new controller, replace the graph
model, run the recovered application or copy unverified proprietary code.
