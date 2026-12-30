# pimas - agent rules (`packages/pimas/`)

<!-- GENERATED from AGENTS.d/ by .github/scripts/gen_agents_md.py - do not edit. -->

`pimas-ui` is a headless reactive what-if model runtime: signals, memos, a fine-grained
store, `speculate` over a shadow graph, and an agent bridge. Zero runtime dependencies.
There is no renderer: `0.2.0` deleted it.

## A memo is lazy and an effect is eager

Applies to: `packages/pimas/src/reactive/reactive.ts`.

A write only marks (PUSH: direct dependents DIRTY, the rest CHECK); memos compute on read and only effects are queued, so never compute inside writeNode or the diamond and equality cut-off break.

## A same-length reorder must ping $KEYS explicitly

Applies to: `packages/pimas/src/store/index.ts`.

A same-length reorder/swap bumps only per-index nodes, which iteration and .length readers do not track; reconcileArray bumps $KEYS itself, a produce splice does not, so use reconcile to reorder.

## A store read outside a reactive scope creates no signal

Applies to: `packages/pimas/src/store/index.ts`.

track() subscribes only when isTracking() is true, so assertions and one-shot reads never allocate per-cell nodes; do not make it unconditional or large stores allocate a signal per cell.

## A write during speculate goes to the scratch, never the raw object

Applies to: `packages/pimas/src/store/index.ts`.

setProperty and every read path (get trap, readField) must honor speculationScratch(); a branch that touches the raw object while speculating commits the what-if and breaks rollback.

## An async action records provenance only after its promise settles and records nothing on throw or reject

Applies to: `packages/pimas/src/agent/bridge.ts`.

Record when the promise resolves so the awaited writes are captured; on a sync throw or a rejection call abort (stop the tap) and rethrow, never push a cause record.

## handleError runs the handler at the boundary's parent scope

Applies to: `packages/pimas/src/reactive/reactive.ts`.

Set currentOwner to the boundary's owner and clear currentObserver around the handler; run it inside the boundary and a rethrow is caught by that same boundary instead of escaping to the next one up.

## introspectGraph is deep-imported from the kernel and reads is the privacy boundary

Applies to: `packages/pimas/src/agent/bridge.ts`, `packages/pimas/src/reactive/reactive.ts`.

The topology walk needs private Reactive node internals, so import it from reactive/reactive.js, not the public export; pass only the exposed reads map or the walk leaks unexposed state.

## Publishing is tokenless OIDC from a GitHub Release

Applies to: `packages/pimas/.github/workflows/publish.yml`.

`publish.yml` mints a short-lived npm credential from its `id-token` permission, so never add `NODE_AUTH_TOKEN` - a stray empty token env shadows OIDC and the publish fails. The publisher is pinned to noahhyden/pimas and that filename.

## reconcile snapshots key to row before mutating

Applies to: `packages/pimas/src/store/index.ts`.

reconcileArray builds byKey from the raw rows BEFORE any setProperty, because writes shift slots; reading prev[i] afterwards matches the wrong row and loses object identity.

## setProperty must refuse the __proto__ key

Applies to: `packages/pimas/src/store/index.ts`.

setProperty returns early on "__proto__" as a prototype-pollution guard; every write (setter, reconcile, produce draft) funnels through it, so never add a write path that bypasses it.

## speculate detaches the observer and owner

Applies to: `packages/pimas/src/reactive/reactive.ts`.

Null currentObserver and currentOwner while hypothetical writes apply and while a shadow read recomputes a memo, or the what-if run subscribes to or owns real nodes and mutates the real graph; restore both in finally.

## Store signals outlive their reader's owner

Applies to: `packages/pimas/src/store/index.ts`.

createSignal never registers on the owner tree (only memos/effects do), so signalFor's signals are held by `nodes` for the store's life; disposing a reader leaves them in place, by design.

## The bridge emit must be untracked or an agent listener entangles the host graph

Applies to: `packages/pimas/src/agent/bridge.ts`.

Wrap emit in untrack: a listener that reads a signal would otherwise subscribe the exposing effect to it, so the agent would alter the host's dependency graph.

## The bridge emit runs inside the exposing effect so isolate each listener and rethrow on a microtask

Applies to: `packages/pimas/src/agent/bridge.ts`.

A throwing agent listener would otherwise break sibling listeners and the host's reactive flush; catch per listener and rethrow via queueMicrotask so it still surfaces.

## The default scheduler is synchronous

Applies to: `packages/pimas/src/reactive/reactive.ts`.

A write returns with its effects already flushed, so a read straight after a write sees the new value; deferring is opt-in via `setScheduler`, and `flushSync` clears the latch so a dropped scheduler callback cannot wedge flushing for good.

## The flush latch clears before the drain

Applies to: `packages/pimas/src/reactive/reactive.ts`.

Clear `scheduled` before flushEffects runs so a write inside an effect is serialized by the `flushing` guard and picked up by the same drain loop; clear it after and that write can be dropped.

## WebMCP teardown is an AbortController because registerTool returns no handle

Applies to: `packages/pimas/src/agent/webmcp.ts`.

Register with registerTool(tool, { signal }) and abort to unregister; keep the document.modelContext then navigator.modelContext lookup isolated in webmcp.ts as the spec still moves.
