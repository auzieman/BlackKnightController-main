# Use `bkc-cli` First

`bkc-cli` is the operator rail for actions that otherwise become ad-hoc shell
glue.

Use it, or a pipeline stage that follows the same pattern, when an action needs
to:

- render a shell/script/config template;
- ship the realized artifact to a remote host;
- execute it with a known environment;
- collect stdout/stderr, status, and proof;
- preserve the command/template history for future runs.

Direct shell is still valid for:

- read-only inspection;
- fast diagnosis during an outage;
- proving a hypothesis once;
- checking the exact state of a target before a pipeline run.

But once the command becomes a deployment step, fold it back into BKC.

## Anti-pattern

```text
ssh target 'large inline shell blob'
ssh target 'slightly different large inline shell blob'
ssh target 'same idea again with a quoting fix'
```

This loses history and causes regressions.

## Preferred pattern

```text
1. capture intent in pipeline/defaults or an operator fragment
2. render a template
3. ship the rendered artifact
4. execute through BKC
5. validate through BKC
6. record the receipt
```

If the work is being filmed, this is not optional. The UI/pipeline should show
the real thing being run.

