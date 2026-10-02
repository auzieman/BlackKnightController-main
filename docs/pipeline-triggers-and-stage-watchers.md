# Pipeline triggers and stage watchers

Direction recorded after the server2 OKD installation on 2026-09-07.
This is an implementation contract, not a claim that these capabilities are live.

## Existing pieces

- `routes/api_v1.py`: authenticated, tenant-scoped automation trigger and run
  readback endpoints. Retry/redeploy actions currently create a new run.
- `services/job_queue.py`: separate regular and slow RQ queues, immediate enqueue.
- `services/automation_runs.py`: persistent run events and locked run updates.
- `services/pipeline_executor.py`: sequential stage execution and an existing
  `skip_completed_stages` mechanism used for review-phase continuation.
- `docs/bare-metal-provisioning-architecture.md`: proposed provisioning events,
  including installer callbacks, first boot and validation.

The inspected API/executor/queue paths do not implement general authenticated
stage callbacks, durable watcher scheduling, or native Git/monitoring/schedule
subscriptions. An external system can already call the generic trigger API.
`waiting-executor` means executor wiring is pending; it must not be reused to
mean an external installer is running.

## Two operations, one event envelope

A trigger starts a new run. A continuation advances a waiting stage in an
existing run. Both record source, event ID, tenant, occurrence/receipt timestamps
and validated payload, but their authorization and state transitions differ.

Start sources: authenticated API, signed Git webhook, monitoring event,
and persisted schedule. Pipeline configuration selects allowed sources and
filters: repository/branch/path, alert identity/state, or schedule/time zone.
A Git run captures an immutable commit SHA and its pipeline payload revision.
Repeated webhook delivery must not launch a second run for the same event.
Monitoring triggers need cooldown and firing/resolved handling. Schedules need
explicit overlap and missed-run policies; do not replay an unlimited backlog.

## Durable external waits

1. Persist a stage attempt, provider operation identity and wait specification
   before submission; include an idempotency key where the provider supports it.
2. Submit the remote work using BKC's rendered, delivered executable payload.
3. Record `waiting-external`, deadline, next probe, last observation and receipt;
   return from the worker job. Preserve the same run and immutable stage plan.
4. Accept a scoped callback or dispatch a short, bounded watcher probe. Each
   observation records progress, failure or completion evidence.
5. Atomically claim the waiting attempt and enqueue its continuation. Resume
   after already completed stages; do not rerun boot/reimage on worker restart.

Submission recovery must distinguish work that was never submitted from work
whose acknowledgement was lost. Reconcile the provider identity before retrying.
Callbacks are bound to tenant/run/stage/attempt and their credentials are never
logged. Duplicate, stale and out-of-order callbacks cannot advance a newer attempt.
Cancel invalidates outstanding attempts. Timeouts and provider failure become
visible terminal outcomes with diagnostics, not an indefinite waiting spinner.

A durable due-work dispatcher must recover waits after restart. Use an atomic
claim plus a persisted enqueue intent/outbox so a crash between updating run
state and enqueueing does not lose a continuation. Delivery can be repeated;
execution must reconcile its recorded attempt before producing side effects.
Neither callback reception nor a sleeping RQ job serves as the scheduler.

## OKD acceptance case

Boot the agent once, then watch its authenticated status API through installer
reboots. Preserve the cluster identity and switch to installed API/operator
checks when that becomes available. Installation completion resumes HCO setup,
then storage and edge publication. Those operator rollouts can also suspend.
The independent debugging pipeline remains callable during every wait.

Acceptance requires restart recovery, duplicate/out-of-order event handling,
callback-versus-poll races, cancellation, timeout, lost submission acknowledgement,
and proof that a recovered wait never repeats destructive boot actions.

The UI should show the wait reason, last progress, next probe, deadline and
links to diagnostic receipts. Separate queue delay, worker execution and external
provisioning elapsed time. An hour-long installer may remain an hour-long
installer while consuming only brief worker jobs and requiring no continuous
operator attention.
