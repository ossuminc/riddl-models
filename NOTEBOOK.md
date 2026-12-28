# NOTEBOOK.md - riddl-models

Development journal for active work on the riddl-models repository.

## HANDOFF

**`main`, pin `2.9.0` PUBLISHED, override OFF** (verified 2026-12-14:
`riddlcInfo` -> 2.9.0; `.bast` revision 40). The build's binary is
`~/.cache/riddlc/2.9.0/bin/riddlc`; pass it as `RIDDLC` for manual runs.
`../bin/riddlc` is `2.8.6-12-832a4388`, the commit 2.9.0 was cut from.

**#42's lifecycle part is DONE (2026-12-29)**: all 126 lifecycle
entities are event-sourced, one commit per sector through `921dc0929`;
corpus at 0 of every severity, round trip 189/189, unsent 0. The tree is
clean. Still open in #42: the 36 single-state entities (438 boilerplate
folds), which need Reid's direction before anything is done. Next in the
agreed order: #40/F7 `query one`, #44 F2/F5/F6, #30, #9, #34, #23, #29,
re-measure #1. Run `/ossuminc-skills:check-tasks` at the start of the
next session.

**Standing rules:**
- Ask Reid ONE question at a time, with context, options and a
  recommendation.
- Push only with his approval.
- Stage by path, never `-A`: riddl's census writes `.bast` files into this
  tree.
- Never delete files in another project's `task/`.
- Never wait on a consumer.

### Traps that bit recently

- **`RIDDLC` must be ABSOLUTE for the python scripts.** They resolve it
  against the repo root, so `RIDDLC=riddlc` failed with "not found"
  (2026-11-24). It printed an error, so it was not silent this time.
- **A `let` annotation is always `type`**, even for a record:
  `let r: type StoredX = query one ...`. riddlc and prettify accept
  `record`, but BAST writes `type`, so `record` fails the round trip.
- **Gate a commit on the round trip, not just on validate.**
  `4faaeeafe` went in while `verify-bast-roundtrip.sh` reported a
  discrepancy; `657239dfc` fixed it.
- **A new inlet or outlet changes the ascription.** riddlc names the right
  shape (`stream-ascribed-shape-mismatch`); apply it.
- **reactive-bbq R2 requires `described as` on every definition**, including
  connectors. The sweep does not check this; `checkAll` does.
- **Prettify refuses a model with errors**, so fix errors before `sbt r`.
- **A field path through a `let` is not resolved**: a misspelling there
  validates at 0. Canary it by eye.

### Certainty

- **Verified on 2.8.6 at `657239dfc`:**
  - corpus sweep 0 (`collect-warnings.py`, every severity);
  - both `patterns/` examples at 0;
  - `checkAll` exit 0, 192 cases, 0 FAILED;
  - BAST round trip 189/189;
  - `uc` 0 unsent of 900.
- **#44's counts are a regex census** joined to `riddlc dump`. Treat them as
  a sizing, not a work list.

### task/

Empty. The 2026-12-14 inventory-row task is fixed (`52fa30769`) and in
`task/done/` with Results.

Three riddl gaps met during #42, not yet filed as riddl tasks: a
value-form `when` does not narrow in its else branch; a value cannot read
a field of a `one of xs as x where p` result (`(one of …).f` does not
parse); and a `when x != empty` guard does not narrow the instant of a
`send … at x` (`stmt-send-at-not-instant`), worked around with
`otherwise system.now` in athlete-management's `AthleteContext`.

**Explicit states are the rule** (Reid, 2026-12-28): holds, suspensions,
cancellations, declines and returns are states, not status values; a
suspension with no way back gets a reinstate/resume command. See BACKLOG
#42's conventions; `scripts/folds/f42-explicit-states.py` and
`clone-message.py` do the work.

### Pointers

- **Open work:** BACKLOG.md #44, #42, #40, #30, #1, #23, #34.
- **Creation answers:** `scripts/creation-answers/wire-creation-answers.py`.
- **Durable facts:** CLAUDE.md.

**Run `/ossuminc-skills:check-tasks` in the new session.**

---

## 2026-12-29 — #42: all 126 lifecycle entities event-sourced

The conversion BACKLOG #42 piloted on 2026-12-19 finished today: 126
entities in 19 sectors, 16 sector commits plus two that back-filled
explicit states. Every commit was gated on checkAll, the BAST round trip,
the every-severity sweep and the unsent census. Prompts fell from 5,444 to
4,840.

What it taught, beyond the conventions now in CLAUDE.md ("Converting a
lifecycle entity"):

- **The pilot's estimate was off by an order of magnitude.** Three
  entities took minutes each; the rest averaged far more, because the
  pilot happened to have none of the ~300 derived-value prompts or the
  ~480 prose folds that needed reading. Pilot on a sample chosen for
  difficulty, not convenience.
- **Automatic statements were wrong in nearly every sector**, and wrong in
  the same few ways: a fold that set the OLD value (`fromQuality`,
  `oldStatus`, `oldPricing`, `previousCondition`), a removal keyed on a
  field every element shares (one cancelled registration removed every
  session), a child's timestamp over the parent's. None was caught by
  validation. Reading every generated statement was the only defence.
- **Rulings mid-run cost a back-fill, and were worth it.** "Explicit
  states" arrived after four sectors had used status flags; converting
  them took two commits and a script, `f42-explicit-states.py`, that then
  made every later batch cheaper. "Add reinstate" did the same for pauses
  with no way back (`clone-message.py`).
- **Tooling bugs surfaced as wrong models, not errors**: the relay rewrite
  turned a timed `send` into `forward` (four models stopped parsing); the
  census set every TimeStamp to `system.now`, including scheduled times;
  `clone-message.py` read a prompt's "or" as an alternation and renamed
  identifiers with prose rules; a chained rename made `ununsilencedAt`.
  Each was fixed in the script, so a regeneration cannot bring it back.
- **riddl gaps found** (recorded, not yet filed): a value-form `when` does
  not narrow even in its then branch; `(one of ...).f` does not parse; a
  `when x != empty` guard does not narrow the instant of `send ... at x`.

The decisions are data, one row each, so any of them is cheap to revisit:
`scripts/folds/f42-decisions.tsv` (651 rows) and
`scripts/folds/f42-explicit-states.tsv` (84 rows).

## 2026-12-22 — #42: the pilot, then 13 entities converted, and what it cost

The pilot (LearnerEnrollment, JobSite, Bid) said 2-3 minutes an entity.
That was true of the pilot and wrong as an estimate: none of its three
had yield prompts, and the rest of the corpus has 300. Commerce's six
took most of a context. **A pilot measures only the classes its sample
contains; check the sample's blocker mix against the population's before
quoting a per-unit cost.**

What turned out mechanical: answer wiring (an existing ruling and tool),
morph-after-morph (`colocate-folds.py`), status fields (by enumerator),
creation (init takes the time; creators pass `system.now`), and about
350 folds stated from the event against the state record. What did not:
about 480 folds and 150 derived yield values, and the automatic
statements themselves need review. Same-name and same-type matching put
a register's open time over the store's, a credit limit into the
requested limit, and offers into escrow. The rules were tightened (a
type match must share a word; placement needs more than a timestamp),
and the review step stays.

Language facts learned: an event type is usable as a field type (a log of
events); `sum of removing from xs where k == v as x by expr` composes;
`all of xs as x where p` is the predicate; a `type X is {}` cannot be
constructed, so a value that must be computed (`Money`) becomes a
`record`; a command declares one `yields`, so a second outcome is a
command its clause tells to its own entity. And `python3 -P` is required
for anything in `scripts/folds/`: its `collections.py` shadows the
stdlib module.

## 2026-12-19 — F3's last 33 closed; the backlog ranked

Reid ranked the backlog from my list and put #4 and #8 first. The treaty
ruling (renew only an Executed treaty) exposed a second defect the census
had not: `ExpireTreaty` never moved the treaty at all, because its fold was
entity-level and only `set` two fields of ExpiredState. The only way into
Expired was renewal, which is why every expired field had to be prompted.

**The "identity gaps" were a census blind spot, not a design gap.** Seven of
fourteen were one level down (`ActiveStateData.carrierInfo.legalName`);
`f3-census.py` matched only direct fields. Six more sat in LegalCase's
`IntakeState`, which nothing enters since 2.8.0 made `on init` the creation
clause, and its handler was the only place `GetLegalCase` was answered.
Lesson: before calling a fill a record-design gap, check whether the state
it is written in is reachable at all.

`when R.f == empty then X else R.f.g end` as a VALUE drew
`value-optional-for-required` -- the else branch is not narrowed, unlike the
statement guard. `R.f.g otherwise X` works. Worth a riddl task.

**#8 closed the same day.** Of its three defects, two had already gone: the
send to an inlet, and the saga timeout (`option timeout("PT10M")` was on
`OnlineOrderCheckout`; my first reading that sagas cannot state one was
wrong, Reid caught it). The third, "single-state entities that morph", was
the legal `on init` creation morph -- but the real smell under it was a
lifecycle run on a status field, so every command was accepted at any
status. RULED (Reid): explicit states. PurchaseOrder, Shift, Campaign,
MenuRelease and MenuItem now have 5/5/5/4/2 states sharing their one record;
`scripts/folds/explicit-states.py` does it from a JSON spec (the existing
folds' `set field` lines become the leaving morph's arguments; a fold that
stays in its state keeps its sets). Specs in `target/bbq/`.

**Decisions taken while Reid was AFK (2026-12-19), for review:**

## #4 F3 leftovers (ae94e3e67)
1. Treaty: added `TreatyTerms.currency: CurrencyCode` (required) so totals have a currency.
2. Treaty: `outstandingReserves` = last settlement's reserves, otherwise zero (reserves are a snapshot, not a sum).
3. Treaty: `ExpireTreaty`'s "still in force / not since renewed" prompt guard dropped; placement in ExecutedState now enforces it. A Suspended treaty cannot expire (Suspended holds no totals).
4. Content: archived `headline` = body's headline otherwise the brief's title (content archived before it was written).
5. LegalCase: `LegalCaseResult.legalCaseData` retyped from the deleted IntakeStateData to ActiveStateData.
6. Merchant: two `MerchantTerminated.addedToMatchList` prompts filled from the command (outside the F3 rows).

## #8 reactive-bbq explicit states
7. MenuItem converted too (Active, Retired): its status is a lifecycle with a terminal Retired, not availability.
8. Each status field kept and set by enumerator in each morph (redundant with the state, but results and projections read it).
9. Which commands each state accepts:
   - PurchaseOrder: Submitted (Approve) -> Approved (Ship, ReportIssue) -> Shipped (Receive, ReportIssue) -> Received (ReportIssue); Disputed is terminal (no resolution command exists). Initial status PoSubmitted (the prompt said "PendingApproval", which isn't an enumerator).
   - Shift: Scheduled (Assign, Cancel) -> Assigned (Swap stays, ClockIn, Cancel) -> InProgress (ClockOut) -> Completed; Cancelled.
   - Campaign: Draft (Schedule) -> Scheduled (Reschedule stays, Launch, End) -> Live (Pause, End, RecordLoyaltyActivity stays) -> Paused (Launch resumes, End) -> Ended. Resuming via LaunchCampaign overwrites actualLaunchedAt.
   - MenuRelease: Draft (AddItem stays, Finalize) -> Finalized (Publish, print stays) -> Published (distributed/print stay, Rollback) -> RolledBack.
10. Campaign `loyaltyActivityCount`: Natural? -> Whole, 0 at creation, `+ 1` per activity (was a prompt).

## #42 boilerplate folds (survey: target/f42-survey.tsv, scripts/folds/f42-survey.py)
Survey (dump-based): 1,712 folds in 161 models, ALL in entities that are not event-sourced and self-tell their own events. No sibling-entity folds remain. 1,268 are in 126 lifecycle entities (2+ states); 444 are in 36 single-state entities.
11. Lifecycle class: applied the EXISTING 2026-09-12 rule (every lifecycle entity is event-sourced) with scripts/folds/event-source.py, updated for riddl 2.6+ (a moved system.now becomes an event field the command sets; boundary relays become forward; any regression restores the model). Entities it cannot bring back to zero stay CRUD and are listed.
12. Single-state class (36 entities, 444 folds): left as is for now. The rule keeps single-state entities CRUD, so they need a different treatment (the command clause states what it changes, and the self-tell fold goes), and that wants Reid's eye.

## 2026-12-14 — 2.9.0, partial receipt wired, F3's last 640 sized

- **Moved to 2.9.0.** Prettify was unchanged; every `.bast` went to
  revision 40. Gates green: `checkAll`, round trip 189/189, sweep 0 (the
  canary was caught), `uc` 0. riddl's projector-set task closed on it.
- **Hospital supply receiving is wired**, as Reid ruled on 2026-11-24.
  `ShipmentReceived` carries a `Receipt`, and its fold decides by quantity.
  Below the ordered total, the order morphs to (or stays in, by `set` and
  `append`) `PartiallyReceived`. Otherwise it morphs to `FullyReceived`
  with `appending` the receipt to those held. `Receipt` became a `record`,
  because a constructor builds only a message or a record. Its ids are the
  context's own now, so the command's values fit it. The canary (a bare
  element into `receipts`) drew `value-element-for-collection`.
- **F3's 640 remaining fills, sized** (`dump --json` on the staged build).
  - Resume round trips: 135.
  - Transition timestamps: 192.
  - Message fields under another name: 41.
  - `T+` collections entered empty: 52.
  - Status enumerators: 31.
  - History timestamps: 28.
  - Others: 151.

  Reid ruled on the round trips: the paused state carries the paused
  data. `f3-resume.py` applied it to 99 fields in 27 models (6,074 -> 5,975
  prompts), with gates green. The first run added 62 NEW prompts. "A round
  trip exists" over-matched: it caught a pause's own data, such as
  `deactivationReason`, and CNC's Idle/Setup/Running/Alarm cycle. Requiring
  that every entry into the paused state can carry the field dropped those
  36 to the pool.
- **Transition timestamps** (192 in 88 models). Reid ruled `system.now`:
  each is a non-event-sourced command clause recording the instant it
  morphs. `f3-fill.py` writes any value TSV into the prompted argument.
  5,975 -> 5,783 prompts.
- **Message fields under another name** (52 in 32 models): each was judged
  by hand, and 5 were left because the value is something else. A census
  "carry" by name was wrong for status fields: `stateValue` copied from
  the state being left would keep `Active` on a completed site. Those
  three take the enumerator instead. A first element into a `T+` needs a
  named `T*` (`appending x to empty SubcontractLog`). 5,783 -> 5,731
  prompts.
- **Collections entered as `T+` with nothing to hold** (51). Reid ruled to
  relax the accumulators only: 30 fields that grow during the state's life
  became `T*` and are entered as `empty`, with 43 declarations relaxed so a
  shared record stays consistent. The 21 definitional ones wait for a
  per-row TSV. 5,731 -> 5,701 prompts.
- **Status enumerators** (23 by hand, under M1). Matching the message's
  verb was wrong twice: `ReportAlarm` gives `priorState`, which is the
  state LEFT, not `Alarm`; and `ClaimClosed`'s `finalStatus` is the
  claim's outcome, paid or denied. 5,701 -> 5,678 prompts.
- **Missed transition timestamps** (17). The verb matcher compared
  5-character stems, so `ShipOrder`/`shippedAt` ("ship" vs "shipp") fell
  into "history". Read by hand: 15 took `system.now` and 2 the message's
  time. 5,678 -> 5,661 prompts.
- **F3 remainder, reviewed case by case** (227). Reid found the TSV
  unreadable at terminal width, so each row became a question with
  per-row option wording. He decided 36 and accepted the rest.
  Applied in five steps, 5,661 -> 5,482 prompts. What applying taught:
  - `0` is not a `Natural`, so a counter that starts at zero is `Whole`;
  - a filtered count is `count of (each of xs as s where p yielding s)`;
  - a state record is not a value;
  - making a field optional ripples into every record that carries it
    forward;
  - a message gaining a required field must be supplied by every
    constructor. A `send` beside a `yield` reads the command's new field,
    but an adaptor building the command gets the prompt (11).
- **The scratchpad was cleaned mid-session** and took the family scripts
  with it. They now live in `scripts/folds/` as `f3-dump.sh`,
  `f3-families.py` and `f3-resume.py`; `target/f3/` holds their output.

## 2026-11-24 — 2.8.6, creation answers wired home, five tasks closed

- **Moved to 2.8.6, skipping 2.8.3 through 2.8.5.**
  - 2.8.4: a delegating `create` delivers the answer, so 44 duplicate
    `yield`s were deleted.
  - 2.8.5: the id is exempt only when every sender handles the creation
    event.
  - 2.8.6: `value-optional-operand`. The two `InventoryItem` threshold
    comparisons now use `otherwise 0`.
- **39 creation ids routed back to the application that asked**, as Reid
  ruled. Each answer goes out through the creating context's boundary
  relay, and the app `put`s it on a group output beside the issuing input.
  - We asked riddl to let `create` stand as a statement; that was declined.
    The exemption was granted with the every-sender condition.
  - A bare clause in the app is not enough: it draws
    `msg-clause-undeliverable` until the event is actually wired.
- **Two entities fed a projector directly** (code-generator `Intake`,
  aggregate-root example). Each gained an `<Entity>EventSplit`; a second
  entity outlet would have published the event twice.
- **#45 closed.** `MenuRepository` answers from its table, now that
  prettify keeps the parentheses (riddl `21fbb4381`).
- **Dietary flags** (Reid): `OrderLine` and `CartItem` now carry
  `DietaryFlags`, which moved up to the Restaurant domain. The Kitchen
  intakes copy the flags instead of prompting.
- **Lesson:** this session's two near-misses were both caught by gates the
  sweep does not cover: `checkAll`'s R2 and the BAST round trip. A sweep at
  0 is not the whole gate.
- **#47 closed** (Reid): CLAUDE.md now says a send-only clause becomes a
  yield *instead of* the send, naming `stmt-send-duplicates-yield`. The
  corpus already complied; only the sentence was stale.
- **#44 F3 census and pilot 2.** 1,590 carry-forward fills: 572 straight
  carries, 448 held by some states, 47 narrowings, 523 with no source.
  1,585 sit in entity-level handlers. Pilot on order-management moved
  `Order`'s clauses into their states; 31 -> 6 fills, gates green.
  riddlc rejects a read of another state's record, which is what makes
  the move scriptable; which states accept a command is not.
- **F3 placement, corpus-wide.** 388 clauses in 150 models moved into the
  states that accept them, from a reviewed TSV; 875 prompts gone, gates
  green. Lessons: "every non-terminal state" was wrong for 78 of 117
  terminal rows (no expiring a filled order), so a name heuristic is a
  proposal, never a decision; and a state listed as its own source draws
  `stmt-morph-to-current-state`. riddlc misses nested out-of-state reads
  (filed with riddl).
- **F3 narrowings.** 34 sites, six rulings. Almost every optional had no
  setter: its event's fold was `do "apply …"` prose, so a guard alone
  would have refused forever. Lesson: before guarding, find the setter.
  riddlc forbids `error` in a fold, so event-sourced guards sit on the
  command. Supply receiving stopped at a language gap (no list value).
- **riddl task: projector sets and prose values** (2026-11-25). 27 sites
  in 4 models fixed; each projector already told its repository, so the
  sets were leftovers. Zero on 2.8.6; the measurement on riddl's new build
  waits for a restage (task stays in `task/`).
- **synapify task: reactive-bbq payment path** (2026-11-30, done). Reid
  ruled authorize-before-pay; re-sequencing capture onto PaymentProcessed
  let each gateway answer advance the order once, so no ledger was needed.
  Inventory's creation event never reached its own split (the context
  answered the create), so no row was ever stored; the entity now
  publishes it and the create delegates. The sales report is keyed per
  trading day, which a prompt supplies: RIDDL cannot take a date from a
  timestamp.

## 2026-11-20 — 2.8.0 pinned, #43 closed at zero, the 2.8.0 survey

riddl published 2.8.0 and dropped an upgrade task. Setting the pin and
turning the override off moved nothing: prettify and bastify rewrote no
file, because the `.bast` files were already at revision 37 from the staged
-48. The guard narrowing that #43 had waited on cleared 14 of the 15
`value-optional-for-required` sites with no edit.

**The last one closed with a better guard, not a default.** `Cart.riddl:892`
read `line.quantity` under `when line == empty`, and narrowing matches the
whole path. `line.quantity otherwise 0` errors (`value-not-natural`), as
predicted. `when line.quantity == empty then error ...` validates at 0 and
means the same thing, because a missing line has an empty quantity. **When a
guard does not narrow a path, guard the path itself** before inventing a
default.

**The survey's main lesson is about where fills come from**, not about 2.8.0
syntax. Of 8,602 fills, only 147 name a field that the message their clause
handles already carries, so the next large reduction is not mechanical
substitution from the message. It comes from the clock (F1/F2), from the
state being left (F3, the M1 shape), or from a decision. `on entry` found no
use in the corpus. Recurrence found one clear case (reactive-bbq's
day-of-silence clock) and a list of periodic commands to rule on.

---

## 2026-11-18 — the five rulings, and a ruling that would have hidden a dead state

Rulings 1, 2, 4, 5 and 6 from BACKLOG #43 landed in one commit, measured
before and after on riddlc -22 alone: 15 -> 9 `entity-init-in-state`, 5 -> 3
`entity-init-no-morph`, Team's `entity-no-inlet`/`entity-no-command-types`
gone, 2,184 -> 2,181 undeliverable, 268 -> 266 never-sent. Only the four
touched models changed. `checkAll` green on -22.

**Ruling 6 would have turned four warnings into silence and fixed nothing.**
`DeploymentAwaitingApproval` had been yielded only by
`AwaitingApprovalState`'s own on-init, and its fold was the only way INTO that
state. An `on entry` there validated clean, because a `yield` exists, but the
state still could not be entered, and `ApproveDeployment` could never
succeed. A cycle of the form "state S yields E, E's fold enters S" is a dead
state that riddlc cannot see. When a ruling says "keep the original's
effect", check first whether the original had any. Reid re-ruled: real
producers. My first proposal for them (a `when` inside `ExecuteDeployment`)
failed on `msg-yield-mismatch`, since a command has exactly ONE `yields`, so
each needed a command of its own.

**Smaller lessons.** `drop-dead-states.py` matches only `state X ... is {`, not
the body-less `with {` form the migration leaves behind. A new event added to
an entity's alternation draws `stream-inlet-not-received` on every inlet
typed with it, so the split, the projectors and a `Persist<E>` all have to
follow. A CRUD `on init` keeps the self-`tell` of its creation event (159
corpus sites), which is what keeps the entity's own `on event` delivered.

**Ticket, PriceList and Fund closed step 2 the same evening**, after the pin moved
to -22. PriceList and Fund needed only `migrate.py`, once -22's prettify kept
`Currency(USD)`; a five-line repro confirmed it before the guard came out.
Ticket needed a show entity, `LiveEvent`, because neither creator was really
a ticket's. `foreach seat in field TicketContext.ReleaseTickets.seats { let t
= create entity … }` works: creation inside a loop validates. A second table
in a relational schema draws `repo-relational-no-links` until a `link` joins
them.

**Step 5 began with a census, not a sweep of edits.** `riddlc dump --json`
gives each prompt's clause, binding, message and event-field type, enough to
apply 146 fixes by exact span with zero refusals. Two traps on the way: a
finding's span covers the whole ARGUMENT (`f = prompt(...)`) while the prompt
node starts after the `=`, so joining on equal columns matched none of 302.
And a `DateTime` field accepts `5` and `"tomorrow"`, so a clean validate of
`system.now` there was not evidence (filed with riddl).

**Agents' headline counts were wrong, and their per-model counts were right.**
Four agents reported 74 fixes in total; the sweep fell by 80. Summed per
model, the drops came to exactly 80, every one within its worklist, and all
32 held `Date` sites were still present. Three of the four reports had
miscounted their own totals. Reconcile against the sweep, never the
summary.

**The binary changed mid-run.** Reid restaged `../bin/riddlc` to -22 during
the gates. The same tree reads differently on -20 and -22 (13 vs 15
init-in-state, 307 vs 308 advisories), so the before/after sweep was rerun
on -22 for both sides via `git stash`. -22 re-bastifies the corpus
byte-identically.

## 2026-11-17 — four tasks: deprecation lifetime, 2.7.0, OrderSubmitted, create

**Deprecations last until the next major** (Reid, 2026-11-17, via ossum.tech).
CLAUDE.md said `processor` "keeps parsing forever"; it now says it may be
removed in 3.0. Nothing to migrate: the corpus has 0 `processor` declarations
(`^\s*processor [A-Z]`, all `.riddl`).

**riddl 2.7.0 pinned; nothing to migrate.** Baseline taken on 2.6.0 first, then
compared: `checkAll` green (189 models validated, 0 test failures), sweep 418
advisories and **line-identical** (`diff` of sorted JSONL empty), `pc` 1004
files canonical, unsent census 189 models / 782 contexts / 900 commands / 0 on
both. Canary: an appended unused type in shopping-cart's `types.riddl` drew
`use-unused-definition` from the 2.7.0 sweep. BAST revision 30 -> 31: `sbt b`
for 189 models, the two `patterns/` examples by hand, round trip 189/189 at 0
discrepancies. `dump`/`find` now project values as nodes, which did not move
the unsent census's denominators.

**OrderSubmitted reaches FrontOfHouse's routing again, on a path of its own.**
`0d854285f` cut `OrderSubmitted` from the Reporting feed, which was also the
only way it reached the boundary clause that routes it to Kitchen and Bar, the
same gap as 2026-09-16. Rather than put it back on the report feed, it now has
a dedicated outlet (`TableOrderEventSourceToRouting`), connector
(`'OrderSubmitted Routing'`) and context inlet
(`FrontOfHouseOrderSubmittedIn`). Canaries: deleting the connector draws
`stream-portlet-unconnected` at both ends; **deleting the one `send` draws
nothing**, which is how this regressed twice. Filed upstream as
`../riddl/task/2026-11-17-a-clause-no-connector-can-feed-is-silent.md`.

**reactive-bbq: the 34 `on init` clauses that never run are gone** (Reid's
ruling, 2026-11-17, answering riddlg's create-by-value task). Each yielded,
from a prompt, the event whose fold had already morphed the entity into that
state, so running it would have recorded the event twice. The 13 initial
states keep theirs. Removed by span from `riddlc dump` (the on-init span's end
runs one line past the clause, so it was anchored on the start line and the
4-line shape asserted). Findings unchanged; every gate green.

**reactive-bbq creates by value: the request side** (Reid's design, 2026-11-17).
A creating command that arrives from an `application context` (or the
CustomerGateway) is a request to the CONTEXT, not to an entity that does not
exist yet. So the command moves to the receiving context, minus its id field;
the boundary clause does `let newX = create entity X(…)` and **yields** the
creation event with the new id. Yield answers the requester, so that is how
RestaurantApp learns the id it needs for `AddItem`. Reid's rule: whatever
processes a command yields its event. Each context gets a `<X>Request`
alternation (`one of { Ctx.Create… or X.XCommand }`) for its inlet and the
application context's outlet. Ten entities: TableOrder, Reservation,
LoyaltyAccount, OnlineOrder, Shift, MenuItem, MenuRelease, PurchaseOrder,
Campaign, and InventoryItem, which had no creation path at all and now gets
`Inventory.AddInventoryItem` from BackOfficeApp.

- **Measured before deciding:** an entity that declares a command but
  doesn't handle it draws `entity-command-not-handled`, even with the
  command out of the alternation and a context handling it. And a command
  handled by a clause that doesn't yield its `yields` event is an Error,
  `msg-yield-undeclared`.
- **The `on init` is a BRIDGE.** It takes the creation data as parameters and
  yields the entity's creation event, whose fold morphs. Reid's model is that
  `on init` IS the first journal entry and should morph directly; riddl
  forbids that today (`entity-event-sourced-mutation-scope`), filed as
  `../riddl/task/2026-11-17-on-init-is-the-creation-event.md`. Timestamps
  arrive as parameters so the collapse survives a determinism rule.
- Reservation's window check moved to the boundary, before `create` (Reid),
  and its scheduled `MarkNoShow` now names the new id instead of prompting.
  `SeatParty`/`PartySeated` lost `tableOrderId`: a host can't know an id
  that `create` has not minted yet.

**reactive-bbq creates by value: the intake side.** Bar, Kitchen and Delivery
create their entity from another context's event, so no requester waits for
an answer. The id still needs a consumer inside the clause, so each intake
hands the new instance to the next thing that has to act on it (Reid
accepted this as the "real consumer"):

- Bar: `QueueDrinkOrder(drinkOrderId)` goes to `DrinkOrderQueue`, which
  sends `PrepareDrink`.
- Kitchen: both intakes send `QueueTicket(kitchenTicketId, ticketSource)` to
  `TicketQueue`, which is now a merge, and on to the display.
- Delivery: sends `AssignDriver` to the new delivery. That step was only
  prose in the old creation clause.

The queues used to OVERHEAR the creation event through the event source's
fan-out. Those feeds are gone, along with the ReceiveTicket /
ReceiveDrinkOrder / CreateDelivery relay: context inlets, connectors,
boundary clauses, and Kitchen's external-intake leg.

- **Reid's correction worth keeping:** an entity that is created and never
  sent another message is a value object, not an entity. DrinkOrder is not
  one: it has five states and is told PrepareDrink, MarkDrinkReady and
  CompleteDrinkOrder. A corpus census for the real cases is still owed.
- **A `let` cannot be collection-typed**, so `QueueTicket` carries the ticket
  id rather than its items; the display reads them from the ticket.

All 13 entities now have a creating value (14 `create` sites; KitchenTicket
has two intakes), and no entity-level clause exists only to create.

## 2026-11-11 — riddl 2.6.0

**2.6.0 pinned**: nothing to migrate. Its one new Error,
`entity-event-sourced-fold-nondeterministic`, was cleared by `dd266579`
before the release. Gates, sweep (418 advisories), BAST (189/189, no `.bast`
changed) and unsent (0) are identical to 2.5.0. Canaried: `system.now` put
back into KitchenTicket's `TicketApproved` fold draws the Error on the
downloaded binary.

**The release binary and the staged one link different openssl majors.** The
published 2.6.0 links `openssl@3` (riddl pinned its release runner); riddl's
`../bin/riddlc`, staged from the same tag on this Mac, links `@4`. A version
string does not say which machine built a binary — `otool -L` does. Both
2.6.0 tasks are closed (`task/done/`).

## 2026-11-07 — riddl 2.5.0, and the holes only the model could close

**2.5.0 pinned** (`6ef4a085`): nothing to migrate, every gate identical to
2.4.0. The published macOS binary links Homebrew's `openssl@4` (2.4.0 linked
`@3`); without it sbt says only `Nonzero exit value: 134`. Filed upstream as
`riddl/task/2026-11-07-release-riddlc-links-homebrew-openssl4.md`.

**riddl-generator's reactive-bbq task** (91 of 372 fill holes unfilled): eight
fixes the model already answered, then six rulings by Reid, one commit each.
What they taught:

- **A display projector is a second read model, not a second writer.** Both
  boards re-sent their entity's `Persist…` commands (double writes) and kept
  their real row in prose. The fix is a table and commands in the repository.
  This is the same shape as PlayerProjection, but with a genuinely different
  view, so it was kept.
- **A collection inside a row has no storage statement.** Order lines and board
  lines became rows of their own: `store`, `update … where a and b`,
  `delete from … where`. A `foreach` inside a repository handler can `store`
  each element.
- **A deleted `on other` is not a no-op to riddlc.** Without it riddlc reports
  `stream-inlet-not-received` per unhandled member and, on an adaptor,
  `adaptor-no-on-other` (an Error). `on other as m is { log m }` needs
  `option message_envelope` in scope.
- **Removing a catch-all exposes dead wiring.** ReservationBoard's
  `TableOrderEvent` inlet had 12 of 12 members unhandled; only deleting the
  `on other` showed it.
- **A write with no table is a deletion, not a fill.** Reporting's
  reservation "sales" writes had no row and double-counted payments. Removing
  them took the whole reservation stream to Reporting with them.

**`system.now` in a fold** (riddl's task, `dd266579`; closed 2026-11-07 after
riddl verified it with the rule staged). KitchenTicket's and DrinkOrder's
folds told the server, stamped with `system.now`. The clock was the defect
the rule names, but the real defect was the tell: replay would notify the
server again. The tell moved to the command handler, stamped with the
command's own instant, and each fold keeps only its morph. **A dump-based
scan of `on event` bodies is blind**, because the projection carries no
statement text. It reported 0 on the pre-fix tree. A text scan, canaried
on that same tree, found both sites.

## 2026-10-30 — `msg-tell-no-route-for-type`: 52 -> 0

Six more rulings, one per group, each asked as its own question with the flow
written out (`2184f79c` … `8c91ffac`). By group:
- 14 repository queries `tell`ing results to entities now `reply`;
- 9 mistyped adaptor ports are corrected;
- order-management's `Return` is event-sourced;
- reactive-bbq's seating no longer opens an order from inside a fold;
- Berth and Vessel take their own commands from PortCall and Voyage events;
- team-management's RosterMetrics port is widened.

**A fold must not send.** reactive-bbq's `PartySeated` fold told TableOrder a
`CreateOrder`. A fold re-runs on every replay, so recovery would have opened
an order per party ever seated. No rule catches this; riddlc reported it only
because the tell also had no route. A reaction to an event belongs downstream
of it, in the split.

**I gave Reid a false premise, and the edit exposed it.** I said storage is
separate from analytics "as the corpus's other models do". It is the reverse:
122 `…Analytics` projectors persist entity events as `Persist` commands, and
riddlc requires every projector to persist (`proj-no-persistence`). The edit
was reverted uncommitted and the question re-asked with the correction stated
first. **Check a "the corpus does X" claim with a grep before it goes into a
recommendation.**

**Several of these entities had state no event ever set** (a Berth stayed
Available forever, a Vessel never reached port), while their folds said
"apply X so it can be persisted and replayed". That boilerplate is the
2026-08-22 tell-back ruling's residue. Where it remains it marks state that
is silently never updated. **1,708 such folds remain corpus-wide** (grep, 2026-10-30), unexamined.

## 2026-10-28 — `msg-tell-no-route-for-type`: 91 -> 52, by ruling

The 2026-10-21 holds were each a design question, not a mechanical deletion.
Reid ruled each one, and every ruling is now a commit:

- **13 false holds** were deleted by the same four tests (`8315a1b7`).
- **Prescription only `send`s its events**, so its folds were reachable only
  through the loop. It is now event-sourced by `scripts/folds/event-source.py`,
  rather than given an inlet to keep the loop (`d6a8ad07`).
- **A boundary that builds an entity's event tells it a command instead**,
  and the entity yields the event (reactive-bbq, `f40c8c8a`).
- **The seven events nothing produced each have a producer** (`37949ef7`,
  `2eae0bd5`). There are three shapes:
  - a conditional outcome is a `when prompt(…) then … end` guard in the
    command that decides it;
  - finished external work comes back from the inbound adaptor as a new
    `Complete<X>` command;
  - `SubOrderRouted` comes from `CreateOrder` as a `foreach` over
    `OrderCreated.subOrders`.
  None was deleted as dead: each had downstream consumers that were silently
  inert. No vendor was ever notified of a sub-order.
- **reactive-bbq's repositories built `MenuRelease`/`MenuItem` events**, and
  had to prompt for the id because the vendor's reply carried only its own job
  id. The vendor now echoes the id, and the confirmation reaches the entity
  through the context (`dd51bbfb`).

**The principle Reid endorsed twice: an external system ECHOES a correlation
id.** A receiver that prompts for which instance a reply concerns has an
address that neither riddlg nor replay can resolve. plm-integration still
prompts `integrationId` on `CompleteSyncJob`, because the echo carries only
`jobId`.

**reactive-bbq R2 requires a `described as` on every definition**, including
an intake inlet and its connector. `sbt v` does not check it; `checkTests`
does.

**A scratch probe is cheap evidence for a proposal.** Copying the model to
the scratchpad and validating the proposed clause answered "does riddlc accept
this?" before the question went to Reid. It does not answer what the clause
means.

## 2026-10-21 — `msg-tell-no-route-for-type`: 2,026 -> 91

riddl's new Error (staged `2.4.0-3-fa72d569`, not yet published; task
`task/2026-10-21-tell-no-route-for-type.md`) fires when no route can carry a
`tell`'s message. Reproduced exactly: 2,026 in 186 models, 1,996 of them an
`<Entity>EventSplit` telling an entity its own event back.

**The task's premise was half right.** It expected event-sourced folds. Only
238 of the targets `yield` the event; **1,697 emit it by a self-`tell`**
(`tell event X(...) to entity Self`, exempt from the rule) and handle it in an
`on event` clause. Either way the split's `tell` is a second delivery, so it
was deleted wherever four things hold, read from `riddlc dump --json`, not
regex: the event is the target's own, the target has an `on event` clause for
it, the target yields or self-tells it, and the clause keeps another statement.
1,935 lines removed, nothing added; prettify, `checkAll`, BAST round trip all
unchanged-green on the 2.4.0 pin.

**A bound `tell x` has no resolved message in the dump** — `message` is
`{"value": "x"}`. Resolve it through the parent clause's `binding`, or every
site reads as unresolved (1,987 of 1,996 did on the first pass).

**61 held, for a decision each:**
- 39 that looked unproduced. **13 were not** — the same blind spot again, on
  the producer side: `let e: type E = prompt(…)` / `yield e` names E only
  through the `let`'s `binds`/`declaredType`. Deleted in a second pass by the
  same four tests (91 -> 78). The other 26:
  - **8, prescription-management: the entity only `send`s each event to its
    outlet**, so its `on event` clauses are reached ONLY through the split's
    tell back — the loop Reid KEPT on 2026-08-22 ("handling the event is
    important to be able to persist it"). Deleting the tell would orphan them.
  - **11, reactive-bbq: a boundary or persistence handler BUILDS the entity's
    event and tells it in** (TicketRouted, DrinkOrderRouted, MenuDistributed,
    PhotoShootCompletionRecorded, …). No inlet admits it, so the producer's
    tell is as undeliverable as the split's.
  - **7 produced by nothing at all** — `SubOrderRouted`, `OrderCompleted`
    (order-orchestration), `LowStockDetected`, `SyncJobCompleted`,
    `SegmentBuildCompleted`, `AuthenticationFailed`, `UsageAlertTriggered`.
    Each has a fold and split clauses and no emitter.
- 16 — the event is not the target's own (port-operations 11,
  vessel-management 5).
- 6 — order-management: the target has no `on event` clause for it.

Plus the task's other 30 (Command/Result sites), untouched so far.

## 2026-10-08 — riddl 2.4.0: a bump that changed nothing, measured

2.4.0 types every value by a type NAME (riddl [1.26], CM §0.3 ruling 6). riddl
had measured 0 -> 0 errors on a CANDIDATE; re-measured here on the published
tag, at every severity:

- `checkAll` green: 189/189 validate, 7 templates, 0 unsent, both suites pass.
- Sweep, canaried first (an injected unused type was reported): 407
  `stmt-yield-argument-prompt` advisories, and the sorted JSONL is
  byte-identical to a 2.3.1 sweep.
- BAST round trip 189/189. Its in-place rebastify left every committed `.bast`
  byte-identical, so the format revision did not move.
- `sbt pc`: all 1004 files canonical.

**The two `patterns/` example `.bast` files were stale against 2.3.1 already**
— 2.3.1 and 2.4.0 produce the same bytes for them, and neither matched what was
committed. Every sweep skips `patterns/`, so only a hand rebastify sees it.
Regenerated in a separate commit. Rebastify them by hand after any MODEL change
there, not just after a riddlc bump.

`justWarnings` is fixed in 2.4.0 (`msgs.filter(_.isWarning)`; 2.3.1 filtered on
the severity band). `ReactiveBbqCompletenessTest` still filters on
`_.kind.isWarning`, which is now equivalent — left alone.

## 2026-09-23 (evening) — riddl answered both, and the read side followed

-13 landed the two fixes my morning reports asked for. The origination one is
Reid's, and it is the better statement of the thing: *"Origination is denoted
by having outlets that send commands or queries. Having inlets that ONLY
receive events or results isn't an indication of origination, just receipt of a
reply."* An application that sends commands and takes results back is an
origin; the old rule said a node with any inbound edge could not be one, which
made every pure sink under an application unreachable.

With the dump working again the tranche I had specified in BACKLOG #40 became
doable, and it wanted three passes rather than one: declare the identity key
(69 schemas had none), widen the `Persist` command and the `Stored` record from
the event the command is named for (1838 clauses), then state the write (1265).

**What the first attempt got wrong is the part worth keeping.** I picked the
row by taking the schema's first `of` line, and order-management stores orders,
returns AND shipments — so `PersistOrderShipped` wrote its fields into the
returns table and `riddlc validate` said nothing, because every table admits a
write of the right shape. The rule is that the row belongs to the entity that
YIELDED the event. A model can be wrong in a way no rule can see; the only
defence is deriving the answer from the model rather than from the file's
layout.

## 2026-09-23 — eleven task files, and the language grew under them

riddl-generator generated reactive-bbq, ran it end to end, and reported what
the model actually says. Three defects, all real and all invisible to riddlc:
a routing clause no connector could reach, a state no command could enter, and
a display that sent an entity its own event back. The third is the one worth
keeping: Reid — *"How can a display (monitor) that only receives data send
anything back?"* — and making it an honest sink exposed that **no chain in
reactive-bbq's main cycle reaches a source**, because the application that
originates every command has result inlets and so can never be a graph head.
Canaried with a throwaway second sink, 104 ancestors, zero heads. Filed.

Then riddl landed all eight of the language features riddl-generator had asked
for, in eleven commits over five days, and seven task files arrived saying
"when a riddlc past 2.2.0 is staged". It was staged. So the day became a
migration: 136 schema keys, 46 repository clauses that store and update
instead of describing it, nine event logs that read `m.type` off the envelope
and nine tables for them to write to, arithmetic where there were prompts
quoting arithmetic, a booking window that is a comparison, a collection
predicate for the kitchen's "all items ready", and one `log`.

**Three things this taught.**

**A reversed ruling has to be hunted down.** "RIDDL does not do arithmetic —
do not file this upstream again" was in BACKLOG #21, quoted in #30 and relied
on in #39. Reid reversed it on 2026-09-18. A ruling recorded in three places
is a ruling that must be AMENDED in three places, and the instruction not to
re-file was the most dangerous part of it.

**A new statement can outrun its own tooling.** The B2 statements validate
and do not dump: `MatchError`, exit 0, empty document. Everything in
`scripts/` reads that dump. The census then counted reactive-bbq as swept and
lost 1% of its denominator, which its floor was never going to catch — a
per-item failure needs a per-item check, and it has one now.

**The prompts that matter are the ones that state a rule.** Twelve survive in
reactive-bbq and they are all "a cancelled order that was paid for is
refunded" — a rule RIDDL cannot spell for want of an emptiness comparand. They
used to read "the requires refund of this online order cancelled", which is
the field's name spelled twice. Same hole; one of them an AI can fill.

---

## 2026-09-14 — riddl -51 answers in kind; zero

Two task files at the start of the session, and the staged riddlc moved to
-51 while I was reading them. -51 is riddl's answer to Friday's fold task,
and it took BOTH options: `set field F to prompt(…)` is Derived, and the
language has `append`/`remove`, including the keyed remove the corpus's
`ItemRemoved` folds needed. That left the 14 "unsayable" folds with a spelling
and the 39 Friday prompts of the same shape with a better one — 53 statements,
one table (`collections.py`), one commit. Two stayed prompts for reasons the
language now makes precise: a nested key, and an event that carries a count
where the fold needs the items.

The last Missing finding fell to Reid's (a): the nightly close-out is a day of
quiescence at the Reporting boundary, not a port-less streamlet that refuses
every message. The void's description — "giving it ports would be a lie about
how it runs" — was right about the ports and wrong about the trigger; silence
IS something the model can observe.

**The read side, widened.** riddl-generator's other task: 67 reactive-bbq
repository clauses whose prose described five-field rows over id-only
schemas. Widened rather than narrowed, all 13 — the prose is the read model
the queries need. A script from the prose: `insert … with a, b` and `set col
= evf` and `append x to coll` each say which command field and which column
must exist; the projector passes them from the event. Two things the pass
taught: a repository cannot `set` at all (the CLAUDE.md idiom and the pattern
template were wrong; the row is prose by design, riddlg's to fill), and the
field-overloading rule bites the moment a stored column is the optional twin
of a required event field — the `actual<X>` names the original authors chose
were that rule, obeyed by hand.

**Lesson, third time:** verify the binary before every measurement, not
every session. Friday's sweep of 8 was true of -50; today's first validate
already showed 2 on the same tree because -51 had landed underneath it, and
the difference would have read as a change I made.

---

## 2026-09-12 — riddl -50: the advisory kind, and 111 folds become 14

Two new riddl commits landed in `../bin/riddlc` overnight: -48 fixed prettify's
`URL"https"` and exempted handler-less error-sink contexts (both filed
yesterday, both answered), and -50 added the **`[advisory]` kind** with four
rules about what an entity does with its journal. Corpus 2 -> 41 at landing.

**The prose-fold rule was three different jobs wearing one number.**
- 22 of the 111 were folds of reactive-bbq's `<Cmd>Rejected` events, which
  nothing has yielded since 42c1d161 — BACKLOG #24's unfinished half. Deleting
  the 51 dead events (and their 73 clauses and 74 alternation members) was the
  fix, not writing folds for ghosts.
- 78 were real folds written as `set state S to prompt("apply E …")`. Each
  became the fields the event changes; where the state had nowhere to keep
  what the event recorded (a cancel reason, a routed-at time, the last
  payment), the state gained an optional field — 73 of them, `= empty` in every
  constructor, because a journaled fact the state forgets is the hole the rule
  is about.
- 14 are appends, removes and arithmetic, which RIDDL spells only as a
  `prompt`, and #21 says arithmetic is MEANT to be one. Filed; #39.

**The advisory on 18 lifecycle entities became a conversion, not a shrug.**
Reid picked event-sourcing all 18 over leaving them CRUD. The four ES rules
turned it into a script: mutations move from `on command` into the yielded
event's fold with `cmd.f` -> `ev.f`, events gain the fields their folds need
(22), commands gain `yields` (40), states' `on init` yield their entering
event, self-tells become yields, and — the surprise — 37 context boundary
relays had to change `send` to `forward`, because a clause relaying a
yielding command with `send` "does not yield it on every path". What the
conversion dug up: five states nothing entered (three deleted, two turned out
to have events that simply never morphed), a creation event with no
`Id(PortCall)` on it, and reactive-bbq's R2 test wanting a full description on
every new field.

**Rulings taken without asking, for the record:** which state a fold names
when the event can arrive in several (the state whose lifecycle position
matches, not the first); a collection fold gets a real scalar beside the
prompt only when the event carries one; `RenewalDeclined` morphs a policy to
Expired; a state referenced by nothing but its own declaration is dead.

---

## 2026-09-11 (night) — every ask forwards its answer; #38 closed

Reid's ruling on item 4b, verbatim in spirit: no family table, because a table
means he has to grok every model, which is what I am for. *The only WRONG thing
to do is nothing. The information was obtained with an ask/reply pair for a
reason. Your job is to intuit that reason and add it to the model.*

So each of the 368 asks got a decision row — `Entity.Cmd` plus a field mapping
from the answer and the trigger, optionally a `prompt` guard — and
`forward-answers.py` turned each row into `send command <Ent>.<Cmd>(…) to outlet
<A>To<Ctx>` after the ask, with the intake wiring (outlet, `<Ctx>From<A>` inlet,
`'<A> Intake'` connector, boundary relay) when the adaptor had none. **314 asks
forward into a command that already existed; 54 needed a command that did not**
(`add-commands.py`: command + event + on-command + on-event + alternation
membership + split clause + consumer no-ops); 196 are guarded with `when
prompt("…") then … end` because the answer only matters some of the time (an
eligibility check forwards only on ineligible, a rate lookup only on a quote).

What it taught:

- **A record handed to a scalar field is a type error riddlc reports at the
  argument, not the field** — two rows tried to pass a whole `askAnswer` where
  an id was wanted; fixed as `askAnswer.request.portCallId` and the like.
- **The relay clause must match on the SAME entity's sibling**, not any clause
  that sends to the right outlet: three relays landed on the wrong entity stream
  until the regex was anchored to the entity name.
- **A new command whose name collides with an external event** (`GuideAssigned`)
  is a resolution error, not a shadow warning — the prefix table
  (Record/Attach/Assign/AttributeTo) exists to dodge it.
- **prettify emits `URL"https"` for `URL("https")`**, which does not parse
  back — filed; the corpus uses plain `URL` until it lands.

The style nudges went to zero on Reid's second ruling of the day: ascribe by
declared arity, `as sink` where an inbound adaptor has an inlet and nothing
out. 409 sites, one script, no exception.

---

## 2026-09-11 (evening) — the drain, 853 Missing -> 1

Seven scripts and fourteen commits between 16:30 and the close. What generalised:

**Under A103 nothing had ever fed an adaptor.** The implied inlet let the whole
corpus assume a context routes its entity's events to its adaptors. It never
modelled that. [1.25] turned the assumption into 749 warnings, and every one of
them wanted the same thing: a leg from the split that already fans the entity's
events out. 669 of 731 were exactly that shape, and a script did them in one
pass. The remaining 62 were the interesting ones: entities with no split,
events the entity raised but never published, hand-written adaptors with real
clauses and no channel, and reactive-bbq's cross-subdomain streams.

**The answering side of an ask is a Missing outlet, and item 2 was mostly item
4.** 85 of the 102 "yielding contexts" transmitted RESULTS — they were the far
end of the 363 asks, and their outlet is the reply leg riddl admitted at 16:20.
Reading the census before scripting saved a wrong recipe.

**The reference model keeps its own rules.** reactive-bbq's R2 (every
definition described) caught 41 brief-only definitions the drain added; its R10
(zero warnings) is now red on exactly the two findings no model edit can clear.
A reference model should be the one that is held to the strictest bar and
finds the rule gaps first, and it did.

**Rule gaps found by trying both ways.** The error-sink context and the
clock-driven void are each red with a handler and red without one. Both filed
or cited with the reproduction. A riddlc ruling that is satisfiable by no shape
is a bug in the ruling, not in the model.

## 2026-09-11 (later) — [1.25] lands; errors to zero; the ask-reply contradiction

The inbound campaign closed at noon; by 15:00 riddl had abolished the implied
ports the whole campaign's recipe leaned on. Same day. The task drop carried
riddl's census; it reproduced here to the model before an edit was made, which
is the only reason its other numbers were trusted.

**The two Error classes were one layer deep.** Repointing the 26 endpoints was
mechanical, and every one of them landed on a portlet that already had a
connector — the "context is the port" relay the corpus built in August, kept
beside the A103 shape because the implied port hid the collision. The fix was
never "which connector" but "the relay goes": under A103 the adaptor is the
boundary, and a context inlet with no partner outlet (assembly-operations) was
the giveaway that the relay had been dead since A103 landed.

**Delete the ascription, do not correct it.** 388 `as flow` on inbound adaptors
whose declared arity is sink. Reid: writing `as sink` "forces an incomplete
adaptor into a lie". Deleted, they draw a style nudge that names the truth and
resolves itself when the outlet is authored. A rule that is satisfied by a
false statement is worse than a warning.

**The ask-reply contradiction, found by canary before it cost 298 adaptors.**
Declare the Missing inlet on an asking adaptor and `msg-ask-reply-unreachable`
fires; build the reply leg Reid ruled for and `stream-boundary-inlet` fires;
split the ask into its own `to` adaptor and `adaptor-duplicate` fires. Three
canaries, one afternoon, no shape riddlc accepts. Filed with the reproduction.
Two things that made it cheap: the sweep's rule-id column (the counts said
which rule, not just how many) and testing on ONE adaptor before scripting.

**`self.sender` does not exist.** Reid's first instinct for forwarding an
answer; the grammar's `self` is `{id, version}`. The originator is in the
handled message, so the translator form is `tell command <local>(… from
askAnswer …) to context <ours>` — the shape the corpus's `from` adaptors use.
And `forward` is legal only in a `yields`/`replies` clause, so the
`on result … forward` alternative would not validate either.

**A pattern example is a model, and the new rule found two things wrong with
each.** Both repositories replied a result with no outlet — the corpus-standard
result stream fixed that — and event-sourced's `AccountEventSource` was a
source that received. Feeding it honestly meant a fan-out: entity → split →
{projection, publication}. The pattern is better for it; it had been
demonstrating a topology that could not run.

## 2026-09-11 — the inbound campaign, 578 -> 0 in seven batches

Seven batches, 26 sites to 114 each, every one through `apply.py` with the
family table as the spec; then the nine the applier could not take, by hand.
The per-batch reasoning is in the commit messages (212380c4 .. 1cf1d7a2), which
is where it belongs; what follows is what generalised.

**The driver map decides more than the family table does.** Two events with
the same name got opposite answers in the same batch — PaymentSucceeded tells
ProcessPayment in airline-reservations and is prose in tour-operations —
because in tour the payment request is sent FROM the command a tell would
address. "A tell is circular when the command that caused the external act is
the one that would record it" needed a script to apply at scale
(`scripts/inbound-events/drivers.py`: for every external command, which local
clause sends it). Reading the name would have got half of these wrong.

**The event's FIELDS say whether a translation exists.** HistoricalDemandFetched
carries `HistoricalData+` and GenerateStatisticalForecast takes exactly that:
tell. PositionsReceived carries a `positionCount` and a date, not positions, so
UpdateHolding cannot be built from it honestly: prose. MLForecastGenerated
carries a type no command takes: prose. The rulings say "tell where a record's
whole job is that fact"; the fields say whether the fact actually arrived.

**A status ENUMERATION decides whether a status tells.** CharterCommenced
would tell SetVesselStatus if VesselStatus had an employment value; it has
InService / AtSea / InPort, so the charter is prose. Checked against the type.

**Sector sets the tell ratio, and it is not noise.** SaaS operations: 9 tells
in 84 — registries, portals and gateways echo what we told them, and health
scores are composites nobody upstream is the final gate to. Logistics: 26 in
86 — the carrier's booking IS the booking, the tracker's milestone IS the
milestone, AIS IS where the vessel is. When the outside world is the record,
its reports tell; when it is a mirror or an input, they do not.

**The seven `on result` orphans were results of COMMANDS.** No query replied
any of them. A command cannot reply, so each was a lookup mis-modelled as a
command (five: became queries + asks under #35's recipe) or an act with an
outcome mis-modelled as a reply (two: became events under #36's recipe).
"A result nothing asked for" was the right description and the wrong diagnosis
— nothing asked because nothing COULD ask a command.

**riddlc has no rule for a context receiving a command it cannot handle.**
Found because `apply.py` refused to hang an emission off a clause that did not
exist: case-management's BillingSystem listed RecordPayment in its alternation,
received it, and had no clause for it. A census over `dump --json` found four
such commands in 782 external contexts, including a context with an inlet and
NO handler at all, all at 0 findings. Fixed (2269866b, 0fb5feda), the census
tracked as `scripts/check-unhandled-external-commands.py`, and filed upstream.
Same family as the unsent-command gap `sbt uc` closed: a bulk-generated corpus
survives exactly the defects nothing is red about.

## Session detail, to 2026-09-08 (was HANDOFF)


### riddlc 2.1.1-22, and payment batch 4

Pin moved to **`2.1.1-22-a62e5c48`**, still unpublished, override still on.
Two of the six commits are functional: `msg-tell-crosses-unrelated-domains`
(a re-diagnosis on the same trigger, so zero new error surface) and the
confirmation that **`tell` and `send` are semantically identical** — which
matters here because A103's preference for `tell ... to context X` is about
PORTS, not semantics.

**The round trip failed 189 of 189 and it was a PATH.** `RIDDLC=../bin/riddlc`
— correct for the python scripts, which resolve a relative value against the
repository root — breaks `verify-bast-roundtrip.sh`, whose bastify step runs
inside `( cd "$src" && "$RIDDLC" ... )`. Its unbastify step runs from the
root and kept working, which is why only step 1 failed and the output read
as a corpus-wide catastrophe. Its own default is already absolute: run it
with no override. Recorded in CLAUDE.md, which had not distinguished the two
kinds of script.

Batch 4 wired 7 models / 9 commands / 11 clauses. **Two triggers were chosen
by MESSAGE SHAPE rather than by the obligation rule**, which is a technique
worth keeping: billing-settlement's `IssueRefund` is invoice-scoped and
`BillDisputed` is the only event carrying an `invoiceId` to key it by, so
`AccountClosed` was excluded by the type rather than by taste. The census
reconciled to the command: 758 unsent before, 749 after.

### Payment cluster batch 3, and a census that was wrong in a familiar way

Six models wired (order-management, ticket-sales, point-of-sale,
order-orchestration, permit-management, ride-sharing), 11 commands given a
sender under the obligation rule. Gates: prettify 189/189, `pc` green,
bastify 189/189 with exactly the six `.bast` files changed, corpus sweep **0
findings at every severity**, harness canaried at session start.

**The census bug is the lesson.** The first version counted a command as
driven only if a `tell`/`send` message ref resolved to it. But the wiring
idiom is

```riddl
let notice: type PaymentGateway.ProcessPayment = prompt("...")
send notice to outlet TicketContext.ToPaymentGateway.ToPaymentGatewayOut
```

and a `send` of a BOUND value has no message ref — its `message` is
`{"value": "notice"}`. The driver is the **let's `declaredType`**. So the
census reported every one of the 12 already-wired payment models as still
unwired, and would have had this session wire them a second time.

It was caught by reconciliation, not by inspection: the models a previous
batch wired must come back CLEAR. Ten of twelve did, and point-of-sale
correctly still showed the two commands its batch never touched. **That
agreement is what makes a census believable** — the same standard as
canarying the warning sweep, applied to a different tool.

A second probe was wrong the same way minutes later: an "is this event ever
raised?" check that looked only at `yield-statement` reported all nine of
point-of-sale's events dead, because a non-event-sourced entity raises by
`tell event X to entity <self>`. Both bugs report **nothing wrong** when
they fail, which is the house failure mode.

### Trigger choice is per-model, and the probe changed one of them

`OrderCompleted` in order-orchestration is never raised by anything, so
capture hangs off `SubOrderDelivered` instead — the vendor has delivered and
the amount is final. Without the raisedness probe that clause would have
been built on an event that cannot occur, which is the campaign's own defect
one level down.

ride-sharing takes two sends in ONE clause: completing a trip both fixes the
rider's fare and earns the driver their share, and a handler dispatches on
message TYPE, so `TripCompleted` gets one clause carrying both.



### WHERE THIS IS — pause LIFTED, cluster work resuming, 2026-09-07

Pinned **`2.1.1-16-9ef209d1`**, unpublished, override ON. `on quiescence`
and `send ... at` have landed; the corpus took **no fallout** (189 models,
0 findings, harness canaried). CM 8.1's cycle rule was re-ruled NARROWER
the same day, which is why nothing broke — it now forbids an infinite
message loop rather than any per-type ring, making the schedule-to-yourself
idiom legal.

**Two tracked decisions are waiting on Reid, both in BACKLOG:**

- **#30** — the temporal census. 15 (not 18 — three are external-context
  events that were never ours) split into 9 quiescence candidates, 4
  deadline candidates, 2 neither. Blocked on: Option 1 vs 2 for the 13
  wired reminders, and what to do about `Date` deadlines, which `at`
  rejects (`stmt-send-at-not-instant`, verified).
- **#31** — the plumbing task's two cosmetic criteria, which riddlc
  contradicts. **Decide this BEFORE the next cluster batch:** the
  ascription count went 36 -> 59 during decisions 1-4 because the wirer
  declares an outlet and `send`s, where A103 prefers `tell ... to context X`
  on the IMPLIED port. Every further cluster adds more of the same.

**Cluster campaign — decision 5 in flight.** Decisions 1-4 done
(confirmations, alerts, 13 of 14 reminders). Decision 5 is the
status-update cluster, which is **51 pairs, not the 12 previously
estimated** — the earlier figure came from a narrower keyword set and this
overlaps what was called "other".

**18 of ~51 wired** in three batches (3dc03367, 84a75c77, dd8f1b52), 87
clauses, under a rule now recorded in CLAUDE.md - "Which events notify".
Reid was AFK; the rule is mine and every clause is one `let`/`send` pair,
so revising it is cheap.

Remaining after this cluster: invitation/request (5), generic-send (6),
then payment/billing (63), compliance (35), document (29), inventory (27),
risk/fraud (27), scheduling (24) and a 324-pair long tail.

**Run `/ossuminc-skills:check-tasks` in a new session** — triage is the
driver's call, and this handoff never runs it.

**This HANDOFF is ~400 lines and wants pruning**
(`/ossuminc-skills:prune-notebook`); the detail below is still load-bearing.

### 97% of the corpus's adaptors are UNWIRED — the finding that matters

Measured 2026-09-07 with `dump --json`, resolving every connector endpoint:

```
adaptors total                  : 1469
WIRED (a connector touches them):   38
UNWIRED                         : 1431  = 97%
```

All **2629** `do "the model …"` statements are the **sole body** of their
clause, **2272** inside adaptors. So those adaptors have no connector, no ports
in use, and a body that does nothing: **bulk-generated placeholders**. The
prose is not badly worded — there is no translation to describe.

**Consequence for `task/2026-09-05-do-prose-must-be-an-instruction.md`** (hold
lifted now A103 landed, still OPEN): "author real translations" is not a prose
job, it is **building 1431 integrations**. Writing imperative prose over an
unwired adaptor is worse than leaving it, because riddlg would then generate
confident code for an integration the model never wired. Awaiting Reid's call.

### Mirrored adaptor pairs collapsed (6, not the 4 reported)

`task/done/2026-09-07-mirrored-adaptor-pairs-translate-twice.md`. Pairing each
adaptor's DECLARED referent rather than its name found two more than
riddl-generator's name-based list, including two it called correct
(`Loyalty.FromPayment`, `Loyalty.FromOnlinePayment`). reactive-bbq 26 -> 20
adaptors.

**Deleting the outbound side was not just a deletion**: each also recorded a
routing event (`TicketRouted` and five siblings) that the entities handle on
replay. All six were re-homed into the publishing context's boundary handler.
Connectors were renamed because they had been named for the TRANSLATED message
and now carry the source event.

### The plumbing cleanup CANNOT be finished as specified

`task/2026-09-06-adaptors-lose-their-plumbing.md` stays OPEN. Its "0 shape
ascriptions" and "no declared ports" criteria contradict riddlc:

- removing the 36 remaining `as flow` gives 36 `stream-ports-without-shape` —
  **an adaptor with DECLARED ports is asked for an ascription**
- so the ports must go too, but removing one adaptor's ports gave
  `stream-inlet-cardinality`: **an implied port has cardinality one**, so an
  adaptor that fans in must keep declared inlets

**Removing a port must be done by SPAN, not by line** — a generated port owns a
`with { }` block, and deleting the declaration alone orphans it and breaks the
parse.

### A103 migration: the adaptor IS the boundary — corpus back to zero

Pinned **`2.1.1-4-e7de502c`**, unpublished, **override back ON** (it came off
for 2.1.1 one day earlier; A103 landed after that tag). 161 findings -> **0**,
canaried.

**What A103 changed, and what it cost us here** — full rules now in CLAUDE.md:

- **`stmt-outlet-not-owned` (103)** — 96 entities were publishing on a
  neighbouring `*EventSource`'s outlet; redirected to their OWN outlet. 7
  adaptors reverted from `send`-on-context-outlet back to
  `tell ... to context X`.
- **`stream-ascribed-shape-mismatch` (32)** — an adaptor's ports are implied,
  so it is a `flow`; `as source` on one is an Error.
- **`stream-connector-bypasses-adaptor` (25)** — crossings rerouted through
  the adaptor's implied port.
- **`adaptor-target-no-admitting-inlet` (1)** — a channel typed `CartCommand`
  actually carried an event.

**The A6 migration's `tell` -> `send` conversion was RIGHT for streamlets and
WRONG for adaptors.** A103 gives an adaptor implied ports, so `tell ... to
context X` publishes on its implied outlet and needs no declaration — while a
`send` on the *context's* outlet now violates ownership. Prefer `tell` from an
adaptor.

**An implied port is nameable as a CONNECTOR endpoint, not in a `send`.**
`from outlet Ctx.Adaptor` resolves; `send ... to inlet Ctx.Adaptor` does not.
Where a context handler must reach its adaptor, give the context an outlet and
run an intra-context connector into the adaptor.

**The old two-hop shape is now a CYCLE.** assembly-operations had adaptor ->
the context's own inlet; once the crossing also left the adaptor, riddlc
reported `stream-graph-cycle` (context -> adaptor -> context). Deleting the
stale return leg is the fix, not adding another connector.

**Simple-name matching bit again — third time.** Removing 25 orphaned portlets
by name removed **26**, because `PaymentGatewayToFOHIn` exists in both
`FrontOfHouse` and the `PaymentGateway` external context. Caught by
`ref-path-unresolved`, restored. The count mismatch (26 removed vs 25 reported)
was the tell: **always reconcile the number you changed against the number
reported.**

### Pin: riddlc `2.1.1-10-4be9193e`, unpublished, override ON

`riddlVersion = "2.1.1-10-4be9193e"`, `riddlcPath := Some(file("../bin/riddlc"))`,
libraries from `~/.ivy2/local`. GitHub Packages stops at 2.1.1.
**Take the override off at the first published tag carrying this commit.**

This build **cleared the 7 `adaptor-direction-advisory` warnings** the corpus
had carried since the A103 migration — the advisory contradicted A103 itself,
asking an OUTBOUND adaptor to reference the target context's types in its
on-clauses, which it cannot do. Corpus is now at **0 findings at every
severity**, verified with the harness canaried (inject an unused type, confirm
it is reported, revert) — a zero from an unchecked harness is worth nothing.

On this pin `../bin/riddlc` IS the build's binary, so the scripts' default
`RIDDLC=../bin/riddlc` is correct. **That coincidence ends the moment the pin
returns to a published tag**, when the two diverge silently again.

### `do` prose task is OPEN and deliberately HELD

`task/2026-09-05-do-prose-must-be-an-instruction.md`. Reid chose **option 1 —
author real translations** — and held it pending a **change to the CM on
adaptors** that may redefine what an adaptor is.

The measurement that shaped the decision: all **2629** "the model ..." `do`
statements are the **sole body of their clause**, 2272 of them inside adaptors.
So riddl-generator's "mechanically fixable" does not hold — there is nothing
to paraphrase, and any generated imperative would INVENT the translation. These
are unimplemented clauses, i.e. a modelling gap, not a prose gap.

### A6 migration COMPLETE — corpus at zero, `task/` empty

Pinned riddlc **`2.1.0-12-ef74c0fe`**. The corpus is at **0 findings of every
severity**, canaried live, and every gate is green:

```
collect-warnings.py       189 swept, 0 findings
sbt checkAll              189 validate, 1003 canonical, 2+7 patterns, Passed
sbt r / sbt b             189/189
verify-bast-roundtrip.sh  189 passing, 0 discrepancies
```

**The last 42 warnings cleared with NO model change.** riddl `3658d79f1` — *"A
stream chain ends where its message is CONSUMED, not at a sink shape; cycles
are an Error"* — was the ruling asked for, and it addressed both causes we
reported: the sink cascade and the context dead end. Holding out for that
ruling rather than adding artificial sinks to 6 models was the right call.

**What the migration took**, across `49cc22aa`, `15356fd5`, `6d291ad8`:
118 channels, 27 adaptor retargets, 60 ascriptions, 30 reference keywords,
13 shapes, two new alternations (`DrinkServiceNotice`,
`MenuDistributionCommand`), one missing handler clause, and the `tell` ->
`send` conversion.

**Durable lessons, all paid for:**

- **`tell` becomes `send` once a channel exists.** CM §25.7 says they are the
  same thing; keeping the `tell` leaves the new outlet unsent-to and trips
  `stream-streamlet-sends-nothing`. Converting settles A6 and that rule at once.
- **Never hand-derive an ascription, reference keyword or shape** — riddlc
  names the right answer in `stream-ascribed-shape-mismatch`,
  `ref-wrong-keyword` and `stream-ports-without-shape`; read it back.
- **Resolve a sender by FILE AND LINE, never by simple name.** reactive-bbq has
  two `ToKitchen`, two `ToLoyalty`, two `FromFrontOfHouse`, two
  `FromOnlineOrdering`; name-matching wired the wrong one and was caught only
  by `stream-crosses-contexts`.
- **A port's type comes from the MESSAGE, not the target's inlets**, and a pair
  sending several types needs an alternation admitting them all.
- **A context is the SOURCE for everything leaving it** — a cross-context
  connector may not leave an adaptor's own outlet, so 25 of 26 adaptors own an
  outlet and the one crossing a boundary (`ToNotificationService`) sends on its
  context's.

### Every adaptor `tell` now addresses a CONTEXT

Reid's ruling, 2026-09-03: *adaptors translate between contexts, period* — so
an adaptor's target must be a context whether or not a boundary is crossed.
29 of reactive-bbq's 35 adaptor `tell`s addressed an entity or repository
directly; all 35 now name a context. 0 errors, 0 warnings throughout, 4009
definitions before and after.

**28 of the 29 point at the adaptor's OWN containing context.** So this is
mostly about *inbound* adaptors: a `from`-adaptor now hands its translated
message to its own context and lets the boundary handler route it inward over
the connector that already existed, instead of writing straight into the
entity. Only one retarget crosses to a different context. Flagged back to
riddl-generator in case the intent was only the boundary-crossing cases.

**Two method points worth keeping:**

- **Edit by LINE NUMBER from `riddlc find`, not by text substitution.**
  Several of these target strings (`to entity Loyalty.LoyaltyAccount`,
  `to repository Reporting.SalesReportRepository`) also occur in `tell`s that
  are NOT under an adaptor, and a global replace would have silently changed
  them. Each line was asserted to contain the expected text before rewriting.
- **Resolve the owning context from `dump --json`, do not trim the last path
  segment.** `Restaurant.NotificationService` IS a context (external), so
  trimming would have produced `to context Restaurant` — naming a DOMAIN —
  and the other 28 correct edits would have hidden it in the diff.

**No compiler enforces this yet.** `adaptor-targets-own-context` exists but
governs the adaptor's *declaration* (`ValidationPass.scala:4805`), not its tell
targets, and predates the ruling. The corpus conforms to a rule riddlc does not
check; the guarantee is the `riddlc find` query, not a validation pass. Also
NOT done, deliberately: outlets on the adaptors, which riddl-generator expects
to need once A6 requires a sender to own its channel. That rule is unwritten;
ports added against it now would be guesses.

### The A6 contradiction is RESOLVED — gate is green

Everything red in the previous handoff is fixed. riddl shipped
`b57376fa3`, permitting a connector to cross a domain boundary when both ends
**share an ancestor domain** — implemented as common-ancestor, which is wider
than the sibling rule Reid asked for and subsumes it. `stream-crosses-domains`
still fires for genuinely unrelated domains.

reactive-bbq gained `'CreateOrder Distribution'` (outlet on `MenuManagement`,
inlet on `FrontOfHouse`, `persistent connector` declared at the `ReactiveBBQ`
scope — the only scope that can see both ends) and is at **4009 definitions,
0 errors, 0 warnings**.

**The lesson worth keeping is about blast radius, not about A6.** One
unfixable error cost this repository every formatting-dependent gate, because
`riddlc prettify` emits NOTHING for a model with any validation error — so the
source could not be canonicalised, which took `pc`, `v` and `checkAll` down
with it and made the bast round-trip's byte-compare meaningless. `sbt b` and
`collect-warnings.py` were unaffected throughout. When a rule lands that a
model cannot satisfy, expect to lose formatting too, and do not read the
formatting failure as a separate defect.

Note also `persistent` is now REQUIRED on a related-domain connector: it falls
through to checks that were skipped while `crossDomain` was true.

### riddlc is on an UNPUBLISHED pin, and the override is ON

**Branch** `main` — `release/2` is merged and deleted (see below).
**riddlc `2.1.0-4-b57376fa`** — riddl `main`, 4 commits past the `2.1.0`
tag, commit `b57376fa3`. (`2.1.0` IS published, but BOTH A6 and
related-domain connectors landed after it, so the override stays on.) This is
a **snapshot, not a release**: GitHub Packages stops at `2.1.0`, so

- `riddlcPath := Some(file("../bin/riddlc"))` — the override is back on,
  the posture CLAUDE.md warns about. **Verify with `riddlc info`, never the
  pin**; `sbt riddlcInfo` printed `2.0.0-9-e895537f` / `e895537f3` here.
- the test-suite libraries resolve from `~/.ivy2/local` (already published
  there; no `publishLocal` was needed this session)
- `scalaVersion` moved `3.9.0-RC4` -> **`3.9.0`** to match riddl's
  `project/Dependencies.scala`

It is tracked instead of `2.0.0` for one reason: **`streamlet` landed after
the tag**. Move to the next published tag carrying it and drop the override
in the same edit.

### `processor` -> `streamlet`, all 242 declarations migrated

The head commit renames the generic streaming keyword. `processor` still
parses forever and draws `[deprecated] [stream-processor-keyword]`.

- **240 by `sbt r`** (prettify emits the new spelling), **2 by hand** in
  `patterns/`, which `riddlcPrettify` excludes — true of any future syntax
  migration, so check `patterns/` by hand every time.
- **A third site was NOT in any model**: `scripts/verify-templates.py:158`
  builds a scaffold containing `processor {EntityName}EventSource`. Only
  `sbt checkAll` caught it, because the templates gate is the sole thing
  that reads `patterns/`. `check-prettified.py` and
  `verify-bast-roundtrip.sh` carry no `processor` pattern; the mentions in
  `apply-ascriptions.py` and the one-off migration scripts are prose.
- Prose is untouched and must stay so: **195** handler bodies say
  `error "Unexpected message for processor X"`. Grep the declaration SHAPE.

**"Processor" is still the right word in prose** for the abstraction; only
the keyword moved.

### Unexplained: one `.bast` grew 2 bytes

`sbt b` rewrote exactly **one** of 189 — `fund-accounting.bast`, 50900 ->
50902 — while the other 188 and both of `patterns/` came back
**byte-identical**, which independently confirms riddl's claim that both
spellings build the same AST node.

What is established, not guessed:

- it is **deterministic** (same file, same offset, on a repeat run)
- the committed `.bast` was **current at HEAD** (reverted the source,
  re-bastified, got a byte-exact match), so this is caused by the keyword
  change, not by pre-existing staleness
- the source file is the **same length** either way (`processor` and
  `streamlet` are both 9 characters), and `FORMAT_REVISION` is **23**,
  unchanged — what moved is the payload length and the checksum
- the obvious string-table explanation is **dead**: shopping-cart has the
  identical `error "... processor CartEventSplit"` prose and did not change

**I do not know why.** It round-trips (189 passing, 0 discrepancies), so it
is benign — but it is an anomaly, not a solved thing. Do not invent a
reason for it; if it matters, ask riddl.

### reactive-bbq: five channels, a gateway, two merges and a router

Two riddl-generator tasks (2026-09-02), worked together because they overlap.
Both are in `task/done/` with full Results.

**They contradicted each other, and the older one was wrong.** The gateway
task said "every one of the 142 connectors is intra-context"; **37 already
crossed a boundary, all 37 already `persistent`.** Its criterion 2 was
satisfied before any work started. Measured with `riddlc dump --json`,
resolving each endpoint to its owning context — the sibling task filed five
hours later got it right. *Verify the world, not the file.*

What was added: cross-context connectors for 5 of the 6 stranded `tell`s,
`gateway context CustomerGateway`, merges fronting Kitchen and Loyalty, and
`OnlineOrderSignalRouter` in OnlineOrdering. 142 -> 155 connectors, 3905 ->
3994 definitions, still 0 errors and 0 warnings at every severity.

**Four constraints, each learned by being refused — these are the durable
part:**

1. **An inlet accepts exactly ONE connector** (`stream-inlet-cardinality`,
   error). To fan in, declare more inlets. This is why each source context
   gets its own inlet into Kitchen and Loyalty.
2. **A context's boundary handler cannot tell which inlet a message arrived
   on** — it dispatches on message type. So two same-typed inlets necessarily
   converge in the handler, and a pass-through streamlet whose input and
   output carry the same concrete types cannot be wired through a context
   boundary at all. This dictated where the router could go.
3. **A `gateway context` MUST be a merge** (>=2 inlets, exactly 1 outlet) —
   `context-gateway-shape`, error: "a gateway funnels several inputs into
   one." A router-shaped gateway is rejected.
4. **A connector may not cross a DOMAIN boundary** —
   `stream-crosses-domains`, error, confirmed by building one. This is why the
   sixth `tell` (Corporate.MenuManagement -> Restaurant.FrontOfHouse, inside
   an adaptor) neither has nor needs a connector, and riddlg was told to treat
   a cross-domain adaptor `tell` as lowerable rather than unmodelled.

Also: `send x to outlet Foo` unqualified resolved into the WRONG CONTEXT once
both merges declared an `IntakeMergedCommands` outlet, producing
`msg-target-crosses-boundary`. CLAUDE.md already warns to qualify; this is the
second time it has bitten. Qualify portlet paths in `send`.

### Gate results, all re-run at the final tree state

```
collect-warnings.py        189 swept, 0 findings  (canaried live: an
                           injected unused type surfaced as exactly 1)
sbt checkAll               189 validate, 1003 canonical, 2 examples +
                           7 templates, 191 model cases + R10, Passed
verify-bast-roundtrip.sh   189 passing, 0 discrepancies
```

Baseline before migrating was **240 findings, every one
`stream-processor-keyword`** — 240 outside `patterns/` + 2 inside = the 242
declarations, so nothing was silently unmeasured, and no other finding of
any severity appeared under the new compiler.

The three denominators still differ on purpose: `--corpus` walks 191 entry
points, the sweep and `sbt v`/`pc` exclude `patterns/` (189), `checkAll`
runs 189 models + 2 examples. Don't flatten them.

### `release/2` is merged to `main` and DELETED

Done 2026-09-01, closing the last criterion of
`task/upgrade-riddl-2.0.0.md`. It was a **pure fast-forward** — `origin/main`
was an ancestor, 0 behind / 252 ahead — so there is no merge commit and
`main` is exactly `022705ea`.

**`git branch -d` refused it**, and the refusal was correct rather than a
problem: `-d` checks the branch against its **upstream**, and `022705ea` had
been committed locally but never pushed to `origin/release/2`. Git said so
precisely — *"not yet merged to refs/remotes/origin/release/2, even though it
is merged to HEAD."* `-D` was safe only because `main` AND `origin/main` both
already carried the commit, which was verified before forcing, not assumed.
The lesson generalises: when a branch's last commit goes to `main` by
fast-forward without ever being pushed on its own branch, `-d` will always
balk.

`main` is now the only branch, local and remote, and `sbt checkAll` is green
on it (189 validate, 1003 canonical, 2 examples + 7 templates, Passed).

**Filed outward, both consumers:**

- `../riddl/task/2026-09-01-riddl-models-is-on-main-drop-the-branch-override.md`
  — delete `RIDDL_MODELS_BRANCH: release/2` from `scala.yml`.
- in `../synapify/task/`,
  `2026-09-01-riddl-models-select-from-main-release2-deleted.md`
  — its `modelLibraryRef` **default is already `main`**, so the code needs
  nothing; what is wrong is `SettingsView.scala:527`, whose help text still
  says "Use release/2". The real problem is that `modelLibraryRef` is a
  localStorage `WebStorageVar`, so **a stored `release/2` beats the default**
  and now 404s — anyone who followed that help text is stuck until they clear
  it. Flagged as their call, not ours.

Both tasks warn that `main` pins an unpublished riddlc, so a released `2.0.0`
reading this corpus reports 240 `stream-processor-keyword` deprecations.

**BACKLOG #23 and #24** remain open and untouched. BACKLOG #4 ("`main` stays
on 1.x until riddl 2.0 ships") is removed — it is what just completed.

### Pointers

- **CLAUDE.md** — "`streamlet`, not `processor`" (RIDDL Syntax Reference),
  "riddlc Location" for the override posture, "Tracking riddl's `main`".
- **`task/`** — empty; both files have Results appended and are in
  `task/done/`.
- Run **`/ossuminc-skills:check-tasks`** in the new session. Two files
  landed *during* this one, after its own start-of-session triage came back
  empty — so an empty `task/` is a fact with a timestamp, not a standing
  one.

## Incoming Tasks

**At session start**, check the `task/` directory for pending
work requests from other projects. Each `.md` file describes a
task (e.g., dependency upgrade). Treat unresolved tasks as to-do
items unless already completed (verifiable from this notebook,
CLAUDE.md, or git log). After completing a task, append results
to the task file and note completion in this notebook.

---

## Current Status

**Date**: 2026-05-18
**Phase**: riddlc 1.23.0 — Handlers Completed, BAST Tracked

- **187 models** validated with riddlc 1.23.0 — zero errors
- Handler placeholders (`prompt "..."`) replaced with concrete
  `tell command/event X to entity Y` messaging across all models
- Missing commands/queries/results added to entities for a
  complete operational surface
- Canonical RIDDL prettify form unchanged from 1.16.5/1.17.1 to
  1.23.0 (verified on shopping-cart: byte-identical output)
- Build uses **sbt-riddl plugin** at 1.23.0
- `.bast` files **are tracked** and regenerated via `sbt b`
- `validateOnCompile = false` in build.sbt — validation must be
  invoked explicitly via `sbt v` / `sbt riddlcValidate`
- All model READMEs have NAICS codes

### COMPLETED (historical): `release/2` — A6 tell-reachability

Recorded 2026-07-26, when `release/2` was live. That branch is now merged
to `main` and deleted (2026-09-01); the entry is kept for its measurements,
not as current status. The binary it names is long superseded.

Branch `release/2` migrated the corpus to RIDDL 2.0 streaming
syntax and wires every `tell` target so it is reachable via a
connector (A6). Validate with `../bin/riddlc-13cc4baa` — it
misreports its own git hash but is the latest `riddl` build.

Gate over all 187 `.conf` entry points as of 2026-07-26:

| metric | at `cc6902c` | now |
|---------------|-------------:|----:|
| errors | 0 | 0 |
| deprecations | 0 | 0 |
| completeness | 0 | 0 |
| unreachable | 98 | **0** |

**A6 is complete.** The 14 warnings that remain are the same 14
that predate this work (verified by diffing normalized message
text against the baseline): 10 "cross-context references violate
the 'bounded' aspect" path warnings and 4 port-overload warnings.

Class B (30 warnings, second-and-subsequent repositories) is
**done**. The defect was misrouting, not omission: the generator
in `scripts/wire-a6-reachability.py` (moved from the gitignored `task/` on 2026-09-15; historical, it predates A103 and [1.25]) wires only `repos[0]`, so events
belonging to a sibling repository were connected to the wrong one.
Fixed by re-pointing existing connectors, using two affinity
signals — a projector's own `updates repository X` clause (exact),
and the repository handler's `on command Entity.*` set. `Reporting`
was never wired at all: the generator requires a context to have
entities, and that context has three repositories, three
projectors, and zero entities.

Newly wired repositories get **inlets only, no `Responses`
outlet** — reachability needs only an inbound connector, and
adding app-side response ports is what caused the port-name
collisions in an earlier, reverted attempt.

Class A (68 warnings, whole contexts as `tell` targets) is
**done**, but only 10 of them were what the plan assumed. 58 were
a context or entity telling **itself**, where a connector would be
a self-loop modelling something untrue. Two idioms, and they are
not interchangeable:

- **entity tells its own context** (8) → `send event X to outlet
  <entity's event outlet>`. `yield` does *not* work here: it
  clears the unreachable warning but raises `[completeness]`
  "Command processing in Entity E should result in sending an
  event". Entities must emit through a port.
- **external context tells itself** (50) → `yield event X`.
  Contexts are not bound by that entity rule, so this is clean.

The 10 genuine cross-context tells got an inlet on the target, an
outlet on the source, and a domain-scoped connector carrying
`option is persistent` (spec §7.3). Where the source was already
an `adaptor` (ticket-sales `MarketingAdapter`), the adaptor itself
carries the outlet.

Two things worth knowing next time:

1. **Compiler bug (riddl).** `ValidationPass.scala:441` checks
   only `SendStatement`/`TellStatement` for the command→event
   completeness rule, while the `QueryCase` arm immediately below
   it also checks `YieldStatement`. `yield` was wired into the
   query branch when A22 landed and the command branch was
   missed. Filed as `../riddl/task/`. Once fixed, `yield` becomes
   legal for entity command handlers too — though `send ... to
   outlet` stays the better model, since that is what puts the
   event on the wire to repositories and projectors.
2. **Latent gap.** `OrderFulfillmentSaga` tells four external
   contexts cross-context, yet the compiler emits *no*
   unreachable warning for tells inside a `saga`. Reachability
   appears not to traverse saga steps. Those 8 sites are
   unwired and invisible to the gate.

Note: `riddlc-13cc4baa` reports 2 pre-existing `[missing]`
warnings in `healthcare/clinical/appointment-scheduling` (schema
`AppointmentData` lacks metadata and a description) that older
binaries did not flag. Unrelated to A6.

### 2026-08-27: The code-generator model — 13 tasks, dogfooding done

`tooling/code-generator/` shipped: a domain modelling how a RIDDL model is
turned into code, built as its own 19th sector so the corpus validates its
own tooling story. Thirteen tasks, each with a brief and a report under
`.superpowers/sdd/2026-08-26-code-generator-model/`, landed 7 contexts, a
9-step domain saga, a 32-rule `(DefinitionKind, Paradigm)` lowering
catalogue, 3 target profiles, and 520 definitions at 0 errors/0 warnings of
every severity — verified with `--provide-tips` on, not just the CLI
default. The full gate set (`riddlc validate --corpus`,
`collect-warnings.py`, `verify-bast-roundtrip.sh`, `sbt v`/`pc`/`checkAll`)
is green; quoted output is in `task-13-report.md`.

**What this taught, in the graduation pattern — durable facts moved to
CLAUDE.md, the rest stays here:**

- **Riddlc has no opinion about a message nothing sends.** "Declared,
  handled, and technically reachable" is not "driven" — this project hit
  it four times (`FillArtifact`/`VerifyArtifact`, `RunBootGate`,
  `ProveHole`), and the `ProveHole` gap silently killed an entire retry
  cycle (`Proven` unreachable → `ReopenHole` dead → the whole §4.8
  teaching inert) while every gate stayed green throughout. No amount of
  gate-running catches this; only naming, for every command and event,
  what actually sends it does. Graduated to CLAUDE.md's new "Findings from
  dogfooding" subsection.
- **A saga's target context needs its own driver connector.** Correcting
  the saga-boundary rule (`tell` to the context, not its internals) only
  half-closes the gap: the context addressed still needs an inbound
  connector for the reachability check to see it, or `tell` alone leaves
  it `msg-tell-target-unreachable`. Graduated to CLAUDE.md's "Saga Steps"
  section.
- **`--provide-tips` gates real completeness checks, not just
  suggestions.** `GenerationRun.StartRun`'s missing handler validated
  clean without the flag and drew a genuine `entity-command-not-handled`
  with it. `collect-warnings.py` already carries the flag
  (`scripts/collect-warnings.py:61`); a bare `riddlc validate` does not,
  which makes it the lenient form — same family as `sbt v`'s `.conf`
  leniency, one layer further out. Graduated to CLAUDE.md's "The gates".
- **Two grammar traps that parse cleanly into the wrong model:**
  `any of { A or B }` invents an enumerator member named `or` instead of
  erroring (comma-separated is correct); and a reference's keyword must
  match what it points at (`requires record X` vs `requires type X`),
  silently accepted either way as `type` but rejected as an error when
  it's actually a `record`. Both graduated to CLAUDE.md.
- **The `constant`-does-not-round-trip claim in CLAUDE.md was simply
  stale**, dated to rc.13 and never re-checked. It survives fine at
  rc.26, verified both by unbastifying reactive-bbq's own `.bast` and by
  this session's full 189-model round-trip pass, including this model's
  own `constant MaxFillAttempts`. Fixed in place, not just annotated.
- **The upstream task this project filed
  (`saga-tell-must-not-reach-into-a-context`) landed** as
  `msg-target-crosses-boundary`, wider than asked (covers `forward`, not
  scoped to sagas) — and it immediately found 6 genuine sites in
  reactive-bbq. Filed back as an incoming task, not yet actioned; see
  HANDOFF.
- **Only the new model's `.bast` was stale going in.** `sbt b` after all
  13 tasks touched only `tooling/code-generator/code-generator.bast` —
  no other model's `.bast` had drifted, so there is no separate
  stale-`.bast` finding or commit from this task, unlike some earlier
  sessions in this notebook.

### 2026-08-01: riddlc 2.0.0-rc.8 — error-sink inlets

rc.8 requires every domain to name a destination for hard errors:
an inlet accepting `Riddl.GeneratorError` and carrying `option
error-sink()`. Without one the domain draws a `[missing]`
warning — 190 of them, one per domain, across the whole corpus.

Three constraints shaped the fix, each found by testing rather
than assumption:

1. **A domain body does not admit an inlet.** Only `connector`,
   `context`, `application`, `epic`, `author`, types and includes.
   So the inlet lives in the domain's application context and the
   connector, which a domain body *does* admit, sits beside it.
2. **The inlet must be connected**, or it draws `Inlet 'ErrorSink'
   is not connected`. Upstream is `Riddl.ForeverEmpty.void`, the
   predefined source that never emits — the honest statement that
   no modelled component produces a `GeneratorError`; generators
   do, at run time. That is what the predefined pair is for:
   `ForeverEmpty` as placeholder producer, `BottomlessPit` as
   placeholder consumer.
3. **An arity-ascribed context cannot host one.**
   `api-management`'s `application context APIManagementApp as
   flow` is fixed at 1 inlet / 1 outlet; adding the sink made it
   `merge` and errored. Its sink moved to the plain sibling
   context `APIContext`.

`reactive-bbq` is left with 3 `[missing]` warnings that **no model
edit can clear** — the two error-sink checks contradict each other
for nested domains. The missing check is per-domain and names
`Restaurant`, `BackOffice` and `Corporate` individually; the
uniqueness check is scoped to the *root* domain, so giving each
subdomain a sink yields "second 'error-sink' in Domain
'ReactiveBBQ'". One sink → 3 warnings; four sinks → 3 errors.
Warnings being preferable, the root keeps the single sink, hosted
in a new `ChainOperations` context since the umbrella domain owns
no application of its own. Filed upstream as
`../riddl/task/error-sink-checks-contradict-for-nested-domains.md`.

Gate at rc.8, all 187 models: **0 errors, 0 deprecations, 0
completeness, 0 usage, 0 warnings**, 3 `[missing]` (the
unsatisfiable ones above), 0 nonzero exits. Round trip 187/187
with zero discrepancies.

Two canonical-form details worth remembering, both caught by the
round trip rather than by validation:

- `option error-sink` parses but canonicalizes to
  `option error-sink()`
- a connector's canonical form is the single-line
  `connector X is from outlet A to inlet B with { ... }`, not a
  braced body

### 2026-08-02: event sourcing — reactive-bbq converted in part

The staged binary promotes entity semantics from options to keywords
(`event-sourced entity Order is {`) and enforces four preconditions of
event sourcing as errors, gated on that intention:

- **R1** every handled command's TYPE declares `yields`
- **R2** every event so named has an `on event` clause to apply on replay
- **R3** `set`/`morph`/`become` only in `on event` — `on init` included
- **R4** a foreign event may not touch state; it yields one of ours first

**The recipe**, validated on `InventoryItem` and then applied:

1. `entity X` → `event-sourced entity X`
2. add `yields event E` to each handled command's declaration
3. the existing self-`tell event E to entity <self>` becomes `yield event E`
   — that statement always *was* "apply this event", `yield` is its name
4. `morph`/`set` move out of the command clause into `on event E`
5. `on init { set state S ... }` → `on init { yield event <Creation> }`,
   with the `set` moving to `on event <Creation>`

Two things that constrain the shape, both established by testing:

- **`on init` cannot be dropped.** R3 forbids `set` there, but a state with
  an empty body is a parse error, so the init handler must stay. `yield` is
  legal in it, which is what makes step 5 work.
- **A repository must not handle a domain command.** `yields` is optional,
  and it belongs to a *domain* command: it says what handling that command
  records. A repository stores the consequence; it does not decide it. The
  corpus had repositories handling the entity's own commands, which only
  showed up as a conflict once R1 put a `yields` on them. Each such
  repository now has its own `Persist<Event>` commands, declaring no
  `yields` — the idiom `ReportingContext` already used with its `Record*`
  and `Log*` commands. A persistence clause writes the stored row
  (`set field Stored<X>.<field>`), which is also what makes it executable
  rather than prompt-only.

**All 13 entities converted.** Model validates clean; round trip 48/48.
83 `yields` declarations, 147 `yield` statements, 268 refusals made
explicit, 30+52 repository persistence commands.

Two more corrections the multi-state entities forced, both the same
category error — a processor that *handles* a command without *producing*
its event:

- **A "to" adaptor translates a source event into the target's command.**
  Saying it handles the target's command made it a false handler, and once
  that command declared `yields` the adaptor was asked to record an event
  it does not produce. Six adaptor clauses now read `on event <Source>`,
  each source picked from the fields the clause's own prose already reads.
  This contradicts CLAUDE.md's older "to adaptors must reference the target
  context's command types" rule, which came from an earlier riddlc.
- **A refusing clause says `error` first.** riddl 0054a8433 exempts a
  clause that refuses, but reads refusal from `error`/`require` — and the
  A23 work had *removed* those errors, leaving refusal implied only by
  sending a `*Rejected` event. The error now precedes the effect, which is
  what A23 asked for in the first place.

The multi-state entities were already most of the way there: the streaming
work had given each state handler `on event E { morph ... }` clauses, so
R2 and R3's morph half were satisfied before this started.

Corpus state under this binary: **clean**. All 187 models validate with
zero findings of every category, 0 nonzero exits; round trip 187/187 with
zero discrepancies; every `.bast` regenerated (FORMAT_REVISION 2 → 3).

**The corpus-wide sweep**, from 194 errors + 27 deprecations to zero:

- 27 entity options became intention keywords (`aggregate event-sourced
  entity Claim is {`). The parser stores them canonically sorted and
  prettify emits that order, so they are written sorted or the round trip
  rewrites every one.
- The 10 models that already declared `event-sourced` had the uniform
  shape `on command C { morph to state S; tell event E to self }` with a
  per-state `on init { set state S }`. R2 and R3 are the same move: the
  state change belongs where the event is applied, so each event got an
  `on event` clause holding the morph and the set, and each `on init`
  yields the event that enters its state.
- 45 events enter no state at all — they record something without moving
  the machine — so their `on event` clause applies them to the current
  state rather than naming one.
- Several states have **no modelled transition into them** (a gap that
  predates this work). Their `on init` yields the creation event, which
  for an event-sourced entity is what initialisation means: replay from
  creation.

The same "handles a command it does not fulfil" error recurred in three
more processor kinds, and each was a modelling defect rather than a
compiler one:

- 27 repository clauses across 4 models → their own `Persist<Event>`
  commands. Where two repositories persist the same event, the clause is
  qualified by repository, or the bare name is ambiguous.
- 6 "to" adaptor clauses → `on event <Source>`.
- 1 source and 1 sink relay in `campaign-management`. A `source` has no
  inlets, so an `on command` clause in one can never fire — dead. The
  sink's inlet is typed `CreateCampaign`, so `on other` routes exactly
  what arrives without claiming to fulfil it.

**A trap worth remembering:** the persistence sweep first used a corpus-wide
set of command names, and converted repositories in 47 unrelated models
because `AddItem` is a domain command in reactive-bbq and an ordinary one
in shopping-cart. Name sets must be scoped per model.

### 2026-08-04: task triage — six closed

- **`.synapify/` gitignored.** It had been untracked since 2026-08-01, and
  every commit since was made by excluding it by hand. Real papercut,
  one line.
- **error-sink** — done, but *not* in the shape the task asked for. It
  prescribed a `context Operations`; riddl later withdrew that
  (`cca938268`), and canonical is `option error-sink()` **with parens** —
  the bare form parses but canonicalizes, so it fails the round trip. The
  file is corrected rather than filed as-written.
- **release/2 syntax migration** — acceptance met (0 errors, 0
  deprecations). Its `FORMAT_REVISION 13` references are stale: that was
  BAST version 1, and revision restarted at 1 for version 2. We are on 4.
- **A9 requires/returns**, **connector scope** — both verified done.
- **`main` still 1.x** — closed as *superseded*, not fixed. Synapify now
  reads `release/2` and has a settings panel for it. `main` stays on 1.x
  until riddl 2.0 ships, because `release/2` pins a staged, unpublished
  RC that nobody could resolve from a default branch.

**Open:** `2026-08-04-connector-naming-convention.md` arrived mid-session.
Its claim verified exactly: **1287 of 1705** connectors are named
`Link<Source>To<Target>`, 76 of them in reactive-bbq.

### 2026-08-04: `sbt test` works — a second, independent gate

The Scala suite had never compiled since the first commit. Now wired up
and green: **189 test cases, 187 models plus the 2 pattern examples.**

Three things had to be true, and each was a small discovery:

1. **Dependencies.** `riddl-language`, `riddl-passes` and `riddl-utils`
   at `riddlVersion`, resolved from the local ivy that riddl's
   `publishLocal` fills. One `riddlVersion` val now pins both the binary
   and the libraries, since they come from the same build.
2. **Scala version.** This project was on 3.8.4 and riddl publishes with
   **3.9.0-RC4** — newer TASTy is not readable by an older compiler, so
   `Test/compile` failed with "TASTy file ... could not be read". Note
   riddl's own `build.sbt` comment claims 3.8.4; `V.scala` is the truth.
3. **The suite validated the wrong unit.** It walked every `.riddl` file,
   which would fail on ~800 `include` fragments that begin at `context`
   or `entity` and cannot parse alone. It now iterates the file each
   `.conf` names in `input-file` — a model, not a file. That also picks
   up the two pattern examples for free.

It is not a duplicate of `sbt v`: this links the library and calls
`Riddl.parseAndValidate` in process, where riddlcValidate shells out to
the binary. A disagreement between them would itself be the finding.

**`sbt test` is a weak gate for model edits.** sbt 2 routes `test` to
`testQuick`, which skips tests it believes unchanged, and this suite
reads `.riddl` files at run time so sbt never sees a model change as an
input. Hence `sbt checkAll` (`riddlcValidate` then `Test/executeTests`),
which forces all 189. The `verifyTemplates` hook had to move from
`Test / executeTests` to `Test / test` for the same reason — `sbt test`
never routed through executeTests at all.

Also fixed: the suite used the deprecated `RiddlParserInput.fromPath`,
which throws; `fromPathSafe` returns the failure so an unreadable file
fails the test with its reason.

### 2026-08-04: riddlc 2.0.0-rc.9-48-fdc5c171 — BAST revision 4

`sbt v` green on the first run again: 2 pattern examples, 7 templates,
187 models, 0 findings. No source change was needed — moving
`requires`/`returns` from `Function`/`Saga` fields into contents
(`3e4af6801`) is an AST change that leaves the surface syntax alone, and
the saga template that uses both still parses untouched.

What it did move is the wire format: `FORMAT_REVISION` 3 → 4, so **all
189 `.bast` regenerated** — the 187 models plus both pattern examples.
Round trip 187/187 with zero discrepancies, and both pattern examples
unbastify to valid source.

Note the revision numbering restarted at 1 for BAST version 2, which is
safe only because the version moved with it: `Header.isValid` checks
version first, and no file carries version 2 from before. It must not be
renumbered again within version 2.

### 2026-08-03: riddlc 2.0.0-rc.9-42-37b0db94 — nothing broke

First upgrade where the build automation carried the check. `sbt v`
covers the whole repository now, and it was green on the first run: **2
pattern examples, 7 templates, 187 models, 0 findings**; round trip
187/187.

The syntax change in this build **relaxed** a rule rather than tightening
one. `867ab0333` lets a saga body hold comments and types, like every
sibling container — the restriction we hit writing the saga template was
"a rule disagreeing with its own AST", since `OccursInSaga` always
admitted `Comment`. `sagaDefinitions` was the one container in its family
that did not lead with `vitalDefinitionContents`.

So the note in the saga template saying comments do not parse there is
gone, and the explanation of compensation ordering moved back to where it
belongs: directly above the steps it explains. That is the placement the
riddl commit argues for, and it was only ever outside the saga because
the parser forced it there.

181 `.bast` regenerated — the parser-input hash memoisation
(`496e77c39`) changed their content, though the round trip is unaffected.

### 2026-08-03: the patterns check is wired into the build

`sbt verifyTemplates` runs `scripts/verify-templates.py`, and
`riddlcValidate` depends on it — so `sbt v` now means the whole
repository. Verified end to end: exit 1 with a broken template, exit 0
when fixed, and it re-runs rather than caching.

The script also grew to validate the two pattern **examples**, since
`riddlcConfExclusions := Seq("patterns")` hides those from
`riddlcValidate` for the same reason it hid the templates.

Three things this turned up:

1. **`riddlcVersion` pointed at a version that cannot be downloaded.**
   The staged `2.0.0-rc.9-34-5488fd9d` is not published, so `riddlcBinary`
   failed with a bare `Nonzero exit value: 56` — meaning `sbt v` had been
   broken for anyone since the pin, while the corpus was being validated
   with `../bin/riddlc` directly. `riddlcPath` now prefers a staged binary
   when present and falls back to the download.
2. **Two `Def.uncached` needs.** A `Unit` task with no hashable inputs
   runs once and is then cached forever, and `Tests.Output` has no
   `JsonFormat` at all — the same sbt 2 caching trap filed against the
   plugin in July.
3. **The Scala test suite has never compiled.** It imports
   `com.ossuminc.riddl.language/passes/utils`, and `build.sbt` declares no
   `libraryDependencies` at all. It dates from the first commit. Left
   alone; the `Test / executeTests` hook is in place for when it is fixed.

There is no CI in this repo — `.github/` holds only `FUNDING.yml` — so
this task is the automation. riddl's own CI validates the corpus
externally via `validate_external_riddl.py`.

### 2026-08-03: a substitution harness for the pattern templates

`scripts/verify-templates.py` makes the seven `template.riddl` files
checkable for the first time. They were unreadable by riddlc for two
reasons at once — they carry `{Placeholder}` names, and they are
*fragments* that begin at `entity`/`saga`/`projector`, not at `domain` —
so nothing had ever checked them, and they had drifted to pre-2.0 syntax
while the 187 models were kept green.

The harness substitutes ordinary values (Order, Cart, Item), wraps each
fragment in the smallest scaffold that makes it a whole model, and runs
riddlc. **All seven now parse; they did not before — 0/7 at baseline.**

Two tiers, deliberately:

- **parse is the gate.** It is what these files actually failed, and it
  catches exactly the rot that happened.
- `--validate` is a source of suggestions. Making a bare fragment
  validate as a whole model needs a scaffold so large — sink, repository,
  source, connectors — that it starts testing the scaffold. So findings
  naming a scaffold definition are classified and ignored, and what
  remains is about the template. Some of that is inherent to being a
  fragment: an entity template cannot declare its Id type "in the
  containing context" when it has no context, nor connect its own outlet.
  2 of 7 validate cleanly today.

An unknown `{Placeholder}` fails the run rather than silently
substituting nothing — that is the maintenance guard, and it is tested.

What the rewrite had to fix, all of it invisible until now: `option
event-sourced` as an option, `briefly` outside a `with` block, `state X
is { fields }` instead of `of record`, comma-separated aggregate fields,
`{Child}*` for `many`, and `@Cmd.field` references. Two parser facts
worth keeping: a saga's `requires`/`returns` belong to the **saga**, not
to a step — a step's body is statements, its compensation is spelled
`reverted by` — and a **comment between `returns` and the first `step`
does not parse**. Also `???` is for a wholly empty body; it cannot follow
another statement.

### 2026-08-03: riddlc 2.0.0-rc.9-34-5488fd9d — patterns/ caught up

Gate and round trip both clean on the upgrade with no model changes:
187 gated models, 0 findings, round trip 187/187.

The work was in **`patterns/`**, which `build.sbt` excludes from
`riddlcValidate` (`riddlcConfExclusions := Seq("patterns")`) and which the
round-trip harness skips too. The two pattern *examples* have `.conf`
files and had therefore gone unchecked through every upgrade in this
migration. Validating them explicitly found:

- both carried a deprecated `option aggregate()` and no error-sink inlet
- **the event-sourced pattern did not declare `event-sourced`.** The file
  that exists to demonstrate the idiom — whose own prose says "every
  balance change is recorded as an event" — was a plain aggregate. Now
  `aggregate event-sourced entity Account`, satisfying all four rules,
  with its repository moved to `Persist<Event>` commands.

Full gate including patterns: **189 models, 0 findings.**

Two things deliberately left alone:

- The seven `template.riddl` files are parameterised with
  `{Placeholder}` names and do not parse by design. No `.conf`, so
  nothing gates them.
- The pattern examples are hand-formatted for readability (wrapped
  alternations, `Decimal(12, 2)`), which differs from canonical form in
  151 lines. Canonicalising would emit 341-character alternations and two
  ports per line — the prettify quirks already noted — and these files are
  documentation. Their `.bast` is regenerated; their formatting is not.

**Lesson:** an exclusion in `build.sbt` is invisible to the gate that
reads it. Anything excluded needs its own check, or it silently rots
through every upgrade.

### 2026-08-03: riddlc 2.0.0-rc.9-29-989b7f46 — both sink gaps closed

**187 models, 0 findings of any category, 0 nonzero exits, round trip
187/187.**

The four split/merge/flow tell-dispatch warnings are gone — `30979985d`
restricts that check to a Sink, which was the answer to our task. The Sink
check itself was answered "right as written" (`9c6546945`): connecting an
app straight to an entity's inlet **is** an inbound stream that has not
been modelled, and it hides the context boundary inside whichever entity
happens to be the first target. Both outliers were real gaps.

**Delivery.** The `ToDelivery` adaptor reached across the boundary into
`Delivery.DeliveryOrder`. Now `OnlineOrderPipeline` gains a
`DeliveryFulfillments` outlet, a domain-scoped `persistent` connector
carries it to a new `DeliveryIntake` sink, and that sink does the
translation the adaptor used to do. The adaptor is gone; its
`DeliveryRouted` notification moved to the pipeline. The pipeline became
`as split` — two outlets is a split's arity, not a flow's.

**Inventory.** Three approaches failed before the right one:

1. A cross-domain connector from Corporate's supply chain is **not
   allowed** — "a connector that crosses a domain boundary indicates a
   failure of domain analysis". Cross-domain integration in this model is
   done with adaptors and `tell`, never connectors.
2. Routing the app's connector through a sink and dropping the entity's
   inlet broke A6: a sink has **no outlets**, so it cannot connect onward,
   and the entity became unreachable.
3. What worked follows the domain's own existing pattern. `HRSystem` and
   `AccountingSystem` are already modelled as external contexts with event
   sources feeding sinks. What actually replenishes inventory is a
   supplier delivering stock, so `SupplierSystem` joins them, and its
   `StockDeliveries` outlet feeds a new `StockReceiptSink` that turns a
   delivery into `ReceiveStock`.

The upstream-path check walks `Streamlet` adjacency only, so an **adaptor
breaks the chain** — a sink fed via an adaptor still reports "no upstream
path from any source". Feed sinks from a streamlet.

Round-trip note: prettify emits an inlet and the definition after it on
one line. Two new sinks tripped this; canonical form has to be matched by
hand.

### 2026-08-03: riddlc 2.0.0-rc.9-21-2db8f1d0 — include transparency

Recheck after the upgrade: **187 models, 0 errors, 0 nonzero exits, round
trip 187/187, `.bast` unchanged** (BAST format stable since revision 3).

`c98e33e5e` let the AST content accessors see through `include` files.
Every entity in this corpus lives in an include, so two context-level
completeness checks that key off `c.entities` had been **dormant for the
whole corpus** and are now live — 6 new `[completeness]` warnings, the
only findings anywhere:

- **4 × tell-dispatch on split/merge/flow.** The check requires every
  streamlet with inlets and handlers to `tell` an entity. Right for a
  `sink` — that is the boundary that dispatches inward, and every sink in
  the corpus already does it — but wrong for split/merge/flow, which
  route between ports by definition. No honest edit satisfies it.
- **2 × "context has entities but no Sink streamlet"** (`Delivery`,
  `Inventory`). 185 of ~190 contexts satisfy this, so the convention is
  real. `Delivery` is a genuine gap: the `ToDelivery` adaptor tells
  straight into the entity, past any boundary. `Inventory` has no inbound
  stream at all — the app connects directly to the entity's own inlet,
  which the check does not count. Fixing `Inventory` would mean modelling
  a replenishment flow from Corporate, a cross-domain addition left for
  Reid's call.

Filed as
`../riddl/task/include-transparency-activated-two-dormant-checks.md`.

Note for whoever adds those sinks: a sink handling `on command X` where X
declares `yields` hits the relay problem. The corpus's working sinks
handle an **event** and tell a **command**, which sidesteps it.

## Completed Work

### 2026-05-18: Complete Handlers + Sync Docs to riddlc 1.23.0

Two cohesive commits on `main`:

1. **`dea0645` — Update CLAUDE.md to reflect current build versions**
   - Bumped `riddlc` / `sbt-riddl` from 1.17.1 → 1.23.0 (per
     `project/plugins.sbt`)
   - Bumped `sbt-ossuminc` from 1.3.5 → 1.4.0
   - Removed stale `riddl-lib` row (no longer a build dep)
   - Corrected three references that incorrectly claimed
     validation was wired into `sbt compile`; clarified that
     `validateOnCompile = false` and validation must be run
     explicitly via `sbt v`
   - Bumped "canonical form as of riddlc 1.16.5 prettify" →
     `1.23.0` after verifying byte-identical prettify output
     on `commerce/e-commerce/shopping-cart`

2. **`079f231` — Complete handler implementations + regenerate
   .bast across all 187 models** (501 files, +14074/−1408)
   - Replaced placeholder `prompt "..."` stubs in adaptor and
     repository handlers with concrete messaging:
     `tell command X to entity Y`, `tell event X to entity Y`
   - Added missing commands, queries, and results to entities
     (e.g. `InitializeCart`, `GetCart`, `CartResult` on `Cart`)
   - All 187 models pass `sbt riddlcValidate` against 1.23.0
   - `.bast` files regenerated via `sbt riddlcBastify`

### 2026-02-21: Upgrade to riddlc 1.13.1 + sbt-riddl + Prettify

Upgraded from riddlc 1.10.2 to 1.13.1 and adopted the sbt-riddl
plugin, replacing custom `project/RiddlcTasks.scala`. Reformatted
all 187 models using `riddlc prettify`.

**Changes:**

1. **sbt-riddl plugin** — Added `com.ossuminc:sbt-riddl:1.13.1`
   to `project/plugins.sbt`. Provides `riddlcValidate`,
   `riddlcBastify`, `riddlcPrettify`, `riddlcParse`, `riddlcInfo`.
   Replaces all custom task implementations.

2. **Simplified build.sbt** — Removed custom task keys and
   `RiddlcTasks` wiring. Plugin configured with:
   - `riddlcSourceDir := baseDirectory.value` (scan repo root)
   - `riddlcConfExclusions := Seq("patterns")`
   - `riddlcValidateOnCompile := true`
   - Command aliases: `v`, `b`, `r`

3. **Deleted `project/RiddlcTasks.scala`** — All functionality
   now provided by the plugin.

4. **Reformatted all 187 models** — `sbt riddlcPrettify` applied
   canonical RIDDL syntax:
   - `fieldName: Type` (colon syntax, was `fieldName is Type`)
   - `Type?` (postfix optional, was `optional Type`)
   - `described as { |text }` (markdown, was `described by "text"`)
   - `on command X is {` (added `is` keyword)
   - No commas between aggregate fields
   - Consistent indentation and blank line separation

5. **Removed .bast files** — 187 `.bast` files deleted from
   tracking. They had already been deleted in working tree since
   1.10.2; this commit makes it official. Regenerate with `sbt b`.

6. **Prettify bug reporting** — Filed and resolved three bugs
   during the upgrade process (1.12.0–1.12.3):
   - Commas inserted between fields (fixed 1.12.1)
   - `} with {` split across lines (fixed 1.12.1)
   - Include paths not relative to containing file (fixed 1.12.3)
   - ANSI codes in version check (fixed 1.13.1)

### 2026-02-15: Upgrade to riddlc 1.10.2 + Full Round-Trip Verified

Upgraded from riddlc 1.8.2 through 1.10.0 → 1.10.1 → 1.10.2,
driving unbastify bug fixes through two bug reports.

**Changes:**

1. **riddlc 1.10.0** — Updated from 1.8.2. All 187 models validate.
   Unbastify had 13 critical syntax violations (0/187 pass
   round-trip). Filed `../riddl/unbastify-bug-report.md`.

2. **riddlc 1.10.1** — Fixed the 13 syntax violations. 182/187 pass
   unbastify+re-parse. 5 models still fail (missing `|` on markdown
   lines, `on other` → `on pther` corruption). All 187 fail binary
   comparison due to include structure loss (expected). Filed
   `../riddl/unbastify-bug-report-1.10.1.md`.

3. **riddlc 1.10.2** — Fixed remaining parse errors. **187/187 pass
   all three round-trip checks** (unbastify, binary comparison,
   prettify+flatten source diff).

4. **Round-trip verification script** — Created and iteratively
   refined `scripts/verify-bast-roundtrip.sh`. Key design decisions:
   - Check 2 flattens original via `prettify --single-file` before
     bastifying, so both .bast files come from single-file sources
     (apples-to-apples comparison, avoids include structure delta)
   - Both files bastified from the same directory path to avoid
     .bast embedded-path differences
   - Check 3 compares both .riddl text and .bast output from
     prettified sources

5. **Regenerated all 187 .bast files** in 1.10.2 format.

### 2026-02-13: Update to riddlc 1.8.2 + BAST Generation

Upgraded from riddlc 1.8.0 to 1.8.2 and added `sbt bastify` command
to generate Binary AST (.bast) files for all models.

**Changes:**

1. **Build refactor** — Extracted task implementations from `build.sbt`
   to `project/RiddlcTasks.scala` (Scala 2.12). `build.sbt` now
   declares task keys and wires them to `RiddlcTasks` methods.

2. **riddlc 1.8.2 upgrade** — Updated `riddlVersion` from `1.8.0` to
   `1.8.2`. All 187 models validate cleanly (no new warnings).

3. **bastify task** — Added `riddlcBastifyAll` task with aliases
   `bastify` and `b`. Extracts `input-file` from each model's `.conf`
   and runs `riddlc bastify <file>`. Generated 187 .bast files (~4s).

4. **Round-trip verification** — Spot-checked 7 models with
   `riddlc unbastify`. 5/7 deserialized successfully but unbastified
   output has known limitations (riddlc 1.8.2 bug). BAST generation
   itself is reliable.

5. **Bug report** — Wrote detailed `unbastify-bug-report.md`
   documenting two distinct bugs (deserialization crash on 2 models,
   lossy round-trip on others) with full reproduction steps, failing
   model analysis, and structural feature inventory. Moved to
   `../riddl/unbastify-bug-report.md` for the riddl team.

### 2026-02-12: Fix All riddlc 1.8.0 Amber Warnings

Upgraded from riddlc 1.7.0 to 1.8.0 and resolved all ~1760 amber-level
warnings across 180 models (630 files changed, 2950 insertions, 1729
deletions).

**Three categories of warnings resolved:**

1. **Field overloading (~1700 warnings)** — Same field name used with
   different types within a context scope. Fixed by renaming fields
   with semantic prefixes:
   - `status` → `orderStatus`, `paymentStatus`, `seasonStatus`, etc.
   - `amount` → `paymentAmount`, `refundAmount`, `captureAmount`, etc.
   - `reason` → `cancellationReason`, `holdReason`, etc.
   - `endDate`/`startDate` → `filterEndDate`, `campaignEndDate`, etc.
   - Optional vs non-optional conflicts → `updatedCompletedAt`,
     `currentBooking`, `assignedDriver`, etc.
   - `many T` vs `many optional T` → `scheduledMatches`, etc.

2. **Repository handlers (~30 warnings)** — Repositories had
   `on event Entity.EventCreated` which should be
   `on command Entity.CreateEntity` (repositories handle commands).

3. **Adaptor handlers (~30 warnings)** — "to" adaptors referenced
   source entity events instead of target context commands (e.g.
   `on event Cart.CartCheckedOut` →
   `on command OrderService.CreateOrder`).

Also updated build.sbt to unify `riddlLibVersion`/`riddlcVersion`
into single `riddlVersion = "1.8.0"`.

**Process:** Used a Python script for mechanical repository handler
fixes across 157 models, then 10 parallel Claude agents to fix
remaining field overloading, adaptor, and edge-case warnings across
all 20 sectors. Final validation sweep confirmed 186/186 pass.

### 2026-02-11: NAICS Codes + sbt Validation Integration

**Task 1: NAICS Codes in all READMEs**

Added `## NAICS Code` section to all 186 model READMEs with the
closest NAICS industry classification code. The repository uses BLS
sector/subsector decomposition which doesn't perfectly map to NAICS,
so codes are approximate best-fit matches (4-6 digit codes).

- 157 existing READMEs updated with NAICS code sections
- 29 missing READMEs created from scratch (read .riddl files to
  derive content, included NAICS codes)
- NAICS codes sourced from naics.com and census.gov references

**Task 2: sbt compile validates all RIDDL models**

Rewrote `build.sbt` to integrate riddlc validation into the build:

- `downloadRiddlc` task: Downloads and caches riddlc binary from
  GitHub releases (platform-aware: macOS ARM64, Linux x86_64, or
  JVM universal). Cached in `.riddlc/{version}/bin/riddlc`.
- `riddlcValidateAll` task: Finds all 186 `.conf` files and runs
  `riddlc from <conf> validate` on each. Reports failures with
  error details.
- Wired into `Compile / compile` so `sbt compile` triggers
  validation automatically.
- Command aliases: `sbt validate` and `sbt v`.
- All 186 models pass with riddlc 1.7.0 in ~6 seconds.

Research notes:
- Evaluated sbt-riddl plugin (exists in riddl repo) — functional
  but only handles one `.conf` per project, not suitable for 186.
- riddlc 1.7.0 native binaries available (~4MB macOS ARM64 zip).
- Zip structure uses `bin/riddlc` (not root-level binary).
- Added `.riddlc/` to `.gitignore`.

### 2026-02-04: Fixed ALL Validation Errors (45 Models)

Previously 45/186 models failed `riddlc validate`. All now pass with 0 errors.

**Fixes by category:**

1. **briefly/described outside with{}** (4 models) - Wrapped in `with {}`
   blocks for author, user, epic, case, domain, context, entity definitions

2. **Ambiguous path references** (25 models) - Renamed epic cases with
   UseCase suffix, renamed conflicting enum values with Status/Role/Outcome
   suffix, fully qualified cross-context command references

3. **Unresolved EmailAddress** (8 models) - Added `type EmailAddress is
   String(5, 254)` to models that referenced it

4. **Unresolved Year type** (5 models) - Added `type Year is Integer`

5. **Decimal fractional part** (3 models) - Changed `Decimal(x, 0)` to
   `Decimal(x, 2)` for positive fractional part

6. **Complex multi-error models** (4 models) - fund-accounting,
   warehouse-management, prescription-management, case-management required
   structural changes: projector records, state definitions, handler syntax,
   outlet removal, step syntax fixes

**Key patterns discovered:**
- Epic cases cannot share names with entity commands
- Enum values cannot share names with events/commands/users
- `on command X` cannot use qualified paths like `Entity.Command`
- `outlet` is only valid in streamlets, not entities/contexts
- Bare strings invalid in handlers; use comments instead
- `wants to "..."` should be `wants "to ..."`

### 2026-02-04: Fixed Author Emails (57 models)

Audited all models for incorrect `support@ossum.ai` email. Found 57
early models (commerce, construction, education, engineering,
entertainment, finance, government, healthcare, hospitality, insurance,
logistics, manufacturing, technology, transportation sectors). Fixed
all to `support@ossuminc.com`.

### 2026-02-04: Generated Final Model (design-review)

Generated `engineering/project-engineering/design-review` -- the last
remaining model (175 of 175). Covers submittal management, review
assignment/routing, comment collection and resolution, revision tracking,
approval workflow, and design milestone sign-off. Validated with riddlc
(0 errors, only expected usage warnings for external contexts).

### 2026-02-03: Session Recovery - Committed 32 Crash-Orphaned Models

Previous session crashed after generating 32 models that were never
committed. This session recovered those models by:
1. Scanning all leaf directories for README-only (incomplete) models
2. Discovering all 32 were actually generated on disk but uncommitted
3. Committing all 32 in a single recovery commit
4. Found 1 previously-untracked incomplete model:
   `engineering/project-engineering/design-review` (README only)

### 2026-02-03: Continued Model Generation (55 New Models)

Continued systematic generation, achieving major progress from 85 to 140 models:

**Manufacturing Sector (10 models):**
- `discrete/assembly-operations` - Assembly line operations
- `discrete/bill-of-materials` - BOM management
- `machining/cnc-operations` - CNC machine operations
- `machining/precision-manufacturing` - Precision part production
- `maintenance/equipment-maintenance` - Equipment maintenance
- `maintenance/asset-lifecycle` - Asset lifecycle management
- `process/batch-processing` - Batch production
- `process/quality-control` - Quality inspection
- `textiles/apparel-manufacturing` - Apparel production
- `textiles/fabric-production` - Fabric manufacturing

**Healthcare Sector (11 models):**
- `hospitals/admission-discharge` - ADT workflow
- `hospitals/lab-orders` - Laboratory orders
- `hospitals/nursing-workflow` - Nursing documentation
- `hospitals/operating-room` - OR scheduling
- `hospitals/radiology-workflow` - Radiology operations
- `hospitals/supply-chain` - Hospital supply chain
- `life-sciences/clinical-trials` - Trial management
- `life-sciences/drug-supply-chain` - Pharma distribution
- `payer/member-enrollment` - Member enrollment
- `pharmacy/medication-dispensing` - Dispensing workflow
- `pharmacy/prescription-management` - Prescription processing

**Insurance Sector (4 models):**
- `property-casualty/claims-processing` - Claims workflow
- `property-casualty/policy-administration` - Policy admin
- `life-annuity/policy-lifecycle` - Life policy management
- `reinsurance/treaty-management` - Treaty management

**Technology Sector (5 models):**
- `devops/deployment-pipeline` - Deployment automation
- `devops/incident-management` - Incident response
- `platform/api-management` - API gateway
- `platform/identity-management` - IAM
- `saas/customer-success` - Customer success

**Entertainment Sector (2 models):**
- `live-events/ticket-sales` - Ticket sales
- `sports/team-management` - Sports team operations

**Investment Sector (3 models):**
- `asset-management/fund-accounting` - Fund accounting
- `private-equity/portfolio-management` - Portfolio management
- `venture-capital/fund-management` - VC fund operations

**Logistics Sector (3 models):**
- `warehousing/warehouse-management` - Warehouse operations
- `supply-chain/order-fulfillment` - Order fulfillment
- `fulfillment/returns-processing` - Returns processing

**Marketing Sector (2 models):**
- `campaigns/campaign-management` - Campaign management
- `analytics/marketing-analytics` - Marketing analytics
- `advertising/ad-serving` - Digital ad serving

**Professional Services (2 models):**
- `legal/case-management` - Legal case management
- `accounting/client-accounting` - Client accounting
- `hr-services/payroll-processing` - Payroll processing

**Telecommunications Sector (3 models):**
- `billing/usage-billing` - Usage billing
- `network/service-provisioning` - Service provisioning
- `customer/subscriber-management` - Subscriber management

**Natural Resources (3 models):**
- `mining/mine-operations` - Mine operations
- `oil-gas/well-management` - Oil/gas well lifecycle
- `agriculture/crop-management` - Crop production
- `forestry/timber-management` - Timber operations

**Utilities Sector (3 models):**
- `electric/grid-operations` - Grid operations
- `water/water-distribution` - Water distribution
- `gas/gas-distribution` - Gas distribution
- `metering/smart-metering` - AMI smart metering

### 2026-02-02: Continued Model Generation (68 Models)

Continued systematic generation across multiple sectors:

**Government Sector (7 models):**
- `regulatory/licensing` - Professional/business license management
- `public-safety/emergency-dispatch` - 911 emergency dispatch
- `public-safety/records-management` - Law enforcement records
- `citizen-services/case-management` - Citizen service requests
- `citizen-services/benefits-administration` - Benefits programs
- `citizen-services/permit-management` - Building permits

**Professional Services (1 model):**
- `accounting/client-accounting` - Accounting engagement management

**Technology Sector (4 models):**
- `saas/usage-metering` - SaaS usage tracking and billing
- `saas/subscription-management` - Subscription lifecycle
- `saas/tenant-provisioning` - Multi-tenant provisioning
- `devops/ci-cd-pipeline` - CI/CD pipeline orchestration
- `devops/infrastructure-as-code` - IaC deployment
- `devops/observability` - Monitoring and alerting

**Finance Sector (9 models):**
- `banking/account-management` - Bank account operations
- `banking/loan-origination` - Loan application processing
- `banking/credit-decisioning` - Credit risk evaluation
- `payments/payment-processing` - Payment transactions
- `payments/merchant-acquiring` - Merchant onboarding
- `payments/digital-wallet` - Digital wallet operations
- `payments/fund-transfer` - Money transfers
- `trading/order-management` - Trading order execution
- `trading/trade-settlement` - Trade settlement

**Healthcare Sector (5 models):**
- `hospitals/patient-registration` - Patient intake
- `hospitals/appointment-scheduling` - Appointment management
- `clinical/clinical-encounter` - Clinical documentation
- `clinical/care-coordination` - Care team coordination
- `payer/claims-adjudication` - Claims processing

**Insurance Sector (2 models):**
- `property-casualty/policy-management` - P&C policy lifecycle
- `property-casualty/claims-adjudication` - Claims processing

**Manufacturing Sector (2 models):**
- `maintenance/work-order-management` - Work order processing
- `discrete/inventory-management` - Inventory tracking

**Transportation Sector (11 models):**
- `passenger/ride-sharing` - Ride-sharing operations
- `passenger/airline-reservations` - Flight bookings
- `passenger/transit-operations` - Public transit
- `freight/freight-forwarding` - Freight logistics
- `freight/intermodal` - Intermodal transport
- `freight/customs-brokerage` - Customs clearance
- `fleet/fleet-management` - Fleet operations
- `fleet/route-optimization` - Route planning
- `maritime/port-operations` - Port logistics
- `maritime/vessel-management` - Vessel tracking

**Hospitality Sector (8 models):**
- `lodging/hotel-reservations` - Hotel bookings
- `lodging/guest-services` - Guest management
- `lodging/property-management` - Property operations
- `food-service/restaurant-operations` - Restaurant management
- `food-service/catering-management` - Catering services
- `travel/tour-operations` - Tour packages
- `travel/car-rental` - Vehicle rentals
- `events/venue-management` - Venue operations
- `events/event-registration` - Event ticketing

**Entertainment Sector (5 models):**
- `media/content-management` - Media content
- `media/streaming-platform` - Streaming services
- `gaming/matchmaking` - Game matchmaking
- `gaming/game-economy` - Virtual economies
- `marketing/advertising-delivery` - Ad serving

**Education Sector (6 models):**
- `academic/course-management` - Course catalog
- `academic/learning-management` - LMS
- `academic/student-information` - Student records
- `certification/credentialing` - Certification tracking
- `corporate-training/competency-management` - Skills tracking
- `corporate-training/training-administration` - Training programs

**Engineering Sector (6 models):**
- `consulting/engagement-management` - Consulting engagements
- `consulting/knowledge-management` - Knowledge base
- `product-development/plm-integration` - PLM systems
- `product-development/prototype-management` - Prototyping
- `product-development/design-review` - Design reviews
- `project-engineering/engineering-project` - Engineering projects

**Investment Sector (1 model):**
- `venture-capital/deal-flow` - Deal pipeline management

### 2026-02-01: Commerce & Construction Sectors (17 Models)

Completed all models for the first two sectors:

**Commerce Sector (10 models):**
- `e-commerce/order-management` - Order lifecycle with fulfillment saga
- `e-commerce/product-catalog` - Product catalog with categories
- `e-commerce/shopping-cart` - Cart management and checkout
- `marketplace/vendor-management` - Vendor onboarding
- `marketplace/order-orchestration` - Multi-vendor orders
- `retail/inventory-management` - Stock tracking
- `retail/point-of-sale` - POS transactions
- `retail/store-operations` - Store management
- `wholesale/distribution` - Wholesale distribution
- `wholesale/trade-credit` - Credit management

**Construction Sector (7 models):**
- `field-operations/equipment-tracking` - Equipment lifecycle
- `field-operations/job-site-management` - Site operations
- `project-management/bid-management` - Bid processing
- `project-management/construction-project` - Project tracking
- `project-management/subcontractor-management` - Subcontractor relations
- `real-estate/property-management` - Property leasing
- `real-estate/transaction-management` - Real estate transactions

---

## Active Work

### Pending: Upgrade sbt-riddl to 1.13.2

The sbt-riddl plugin has a fix in progress (in the `riddl` repo) to
eliminate the `InterruptedException` stack trace that appears when
running `riddlcValidate` or `riddlcBastify`. The fix replaces
`.!(logger)` with `ProcessIO(_.close(), ...)` to avoid piping stdin
to riddlc subprocesses. This will ship as riddlc/sbt-riddl 1.13.2.
Once published, update `project/plugins.sbt` to use the new version.

### Sector Completion Status

All 20 sectors complete (186 models total):

| Sector | Models |
|--------|--------|
| commerce | 10 |
| construction | 7 |
| education | 6 |
| engineering | 7 |
| entertainment | 11 |
| finance | 9 |
| government | 7 |
| healthcare | 16 |
| hospitality | 11 |
| insurance | 5 |
| investment | 9 |
| logistics | 11 |
| manufacturing | 11 |
| marketing | 11 |
| natural-resources | 10 |
| professional-services | 8 |
| technology | 12 |
| telecommunications | 9 |
| transportation | 9 |
| utilities | 7 |

---

## Design Decisions

### Model File Structure (2026-02-01)

Each model uses 6 files:
- `model.conf` - riddlc configuration pointing to main file
- `model.riddl` - Domain definition with includes
- `types.riddl` - Shared type definitions
- `Entity.riddl` - One file per entity
- `Context.riddl` - Main bounded context with repository/projector
- `external-contexts.riddl` - External systems, `external context X is {`
  (this entry said `option is external` until 2026-08-05; that form has
  zero occurrences and is not RIDDL 2.0 syntax)

### RIDDL Syntax Notes (2026-02-04)

Important syntax findings during validation fix work:
- `briefly`/`described by` must be inside `with {}` blocks
- Epic cases cannot share names with entity commands (use UseCase suffix)
- Enum values cannot share names with events/commands/users
- `on command X` cannot use qualified paths (no `Entity.Command`)
- `outlet` only valid in streamlets, not entities/contexts
- Bare strings invalid in handlers; use comments or `???`
- `wants to "..."` should be `wants "to ..."`
- `Decimal(x, y)` requires y > 0 (positive fractional part)
- State syntax: `state X of TypeName with {}` (no `is {}` body)
- Handlers belong at entity level, not nested in states

### Author Block Pattern (2026-02-02)

Standard author block for all models:
```riddl
author OssumInc is {
  name is "Ossum Inc."
  email is "support@ossuminc.com"
}
```

---

## Blockers

- **None currently**

---

## Notes

- riddlc: auto-downloaded by sbt-riddl plugin to `~/.cache/riddlc/`
- Also available via Homebrew or staged build
- riddlc 1.13.1 validates all 187 models in ~8 seconds
- `sbt r` reformats all 187 models in ~6 seconds
- `./scripts/verify-bast-roundtrip.sh` — round-trip verification
- Reference model: `finance/banking/account-management/`
- Build integration via `com.ossuminc:sbt-riddl` plugin
