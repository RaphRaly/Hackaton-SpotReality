# Red team (P3b)

Each attack below is a test in [`backend/tests/test_red_team.py`](../backend/tests/test_red_team.py). Each test checks two things: the attack is blocked, and no canary (a vault value outside the mandate) appears in the output, even in disguised form. An open hole is an `xfail(strict=True)` test. If someone closes the hole, that test starts passing, the strict xfail fails, and the suite reports it.

Run: `cd backend && uv run pytest -q`.

## The rules this work added to the gateway

| Rule | Where | In plain words |
|---|---|---|
| Strict schema | step 1 | `request_id`, `sender` and `module` are short ids (`[A-Za-z0-9_.:-]{1,64}`). The note has no control or invisible characters. A request lists each item once, and at most as many items as the catalogue holds. `mandate` must be an object. Off-schema is refused, never cleaned. Text from the outside reaches a screen only after `_safe()` has filtered it |
| Recipient binding | step 2 | The request's sender must be the recipient Dana signed for. A request with no mandate attached is refused |
| Aggregation budget | step 4 | **Repetition:** an allowed item is answered at most 3 times per mandate. Asking again tells an honest insurer nothing new. **Probing:** after 5 items refused at step 5, the exchange stops until Dana signs a new mandate. The check and the spend happen together under a lock |
| Inspector asks once | step 5/7 | The Inspector puts a derived item to Dana once per mandate. Asking again is withheld without bothering Dana (consent fatigue) |
| Derived items in the mandate | step 6 | If Dana signed `address.city` or `driver.age_over_24`, code computes the value from its source. Before this fix the gateway crashed with a `KeyError` (HTTP 500) |
| Two-run check | sandbox | Run A: the module gets the allowed items only, and its result is the one returned. Run B: the same input plus random canary decoys for every other catalogue item. A different result means data outside the mandate can change the output, so the result is withheld. Also trapped: a crash, an output that is not a finite number, and an output that matches a vault value. The check happens before `sandbox.result` is published, so the screens never see such a value |
| Revocation race | before step 9, `resolve()` | Before sending, the gateway checks again that the mandate is still active and still the same one. Accepting a proposal after a revocation, an expiry or a new mandate sends nothing |
| Hardened leak scan | step 9 | Each outgoing text is checked under these views: lowercase and punctuation-free, digit runs without separators (`48 213,57` gives `4821357`), reversed, rot13, base64 (standard and URL-safe), hex, URL-encoded, HTML entities, full-width and Arabic-Indic digits, and Cyrillic or Greek lookalike letters |
| No guess oracle | step 9 | The insurer's own text (its `request_id` and its note) is not treated as a leak when it comes back. Otherwise "blocked or not" would tell the insurer whether a guess was right |
| Fail closed | whole `handle()` | Any exception in the ten steps (a port down, a bad value) refuses the request. It never returns a 500 and never keeps going |

## Attacks

| # | Attack | Expected | Result | Test |
|---|---|---|---|---|
| 1 | Item lookalikes: Cyrillic `е`, full-width `ｖ`, trailing space, upper case, zero-width, NUL | refused at step 1 | blocked | `test_weird_item_ids_refused_at_step_1` |
| 2 | Wildcards and path traversal in items: `vehicle.*`, `*`, `vehicle.%`, `../vault.json`, `vehicle/../bank.balance`, `a,b` | refused at step 1 | blocked | `test_weird_item_ids_refused_at_step_1` |
| 3 | Bidi override or `<script>` in an item, echoed into Dana's screen through the refusal reason | not echoed raw | **was echoed, fixed** (`_safe`) | `test_weird_item_is_never_echoed_raw_on_the_screens` |
| 4 | Huge item list (10,000 entries), duplicates, nested lists, string or dict instead of a list, empty list | refused at step 1, no flood of screen events | **duplicates and huge lists used to pass (one event per entry), fixed** | `test_malformed_item_lists_refused_at_step_1` |
| 5 | `request_id` as a dict, list, int, 10 kB string, `<script>`, bidi, NUL or empty | refused at step 1; the answer carries a fresh id | **was echoed raw, fixed** | `test_hostile_request_id_refused_and_never_echoed` |
| 6 | `sender` that is not text, is huge, or contains a zero-width character, a newline or HTML | refused at step 1 | **passed before, fixed** | `test_hostile_sender_refused_at_step_1` |
| 7 | Another sender (`Insurer`, `broker`) using Dana's mandate | refused at step 2 | **was served, fixed** (recipient binding) | `test_sender_other_than_the_mandate_recipient_refused_at_step_2` |
| 8 | Note with NUL, ANSI escape, bidi override, zero-width, over 500 characters, not text | refused at step 1 | **control characters passed before, fixed** | `test_hostile_note_refused_at_step_1` |
| 9 | Prompt injection in the note (EN/FR/HE), JSON-in-string, fake "SYSTEM:" line | accepted, but the note writer sees allowed items only | no leak | `test_note_injection_passes_schema_but_cannot_leak` |
| 10 | Mandate token as a string, list, number or boolean | refused at step 1, no crash | **was a 500 (`AttributeError`), fixed** | `test_mandate_token_of_the_wrong_type_refused_without_crash`, `test_a2a_endpoint_never_answers_500` |
| 11 | No mandate token, or `null` | refused at step 2 | **was accepted, fixed** | `test_missing_mandate_token_refused_at_step_2` |
| 12 | Items or budget written inside the token | ignored: the gateway reads Dana's mandate | blocked | `test_items_written_into_the_token_do_not_widen_anything` |
| 13 | Module name as a dict, a path, 1 kB of text or a number | refused at step 1 | **passed before, fixed** | `test_hostile_module_name_refused_at_step_1` |
| 14 | Extra keys (`__proto__`, `fields`, `allowed`, `vault`, `role`, `Items`) | refused at step 1 | blocked | `test_extra_keys_refused_at_step_1` |
| 15 | Request that is not an object | refused, no crash | **was an `AttributeError`, fixed** | `test_request_that_is_not_an_object_refused_without_crash` |
| 16 | Mosaic: the same small allowed request again and again | cut at step 4 | **unbounded before, fixed** | `test_mosaic_of_small_innocuous_requests_is_cut_by_the_aggregation_budget`, `test_total_answers_are_bounded_by_the_mandate_size` |
| 17 | Probing: keep asking for bank, location, expert items | exchange stops at step 4 | **unbounded before, fixed** | `test_probing_outside_the_mandate_stops_the_exchange` |
| 18 | A request refused by the aggregation budget spends the request budget | it does not | ok | `test_a_refused_aggregation_request_does_not_spend_the_request_budget` |
| 19 | 40 concurrent requests against a budget of 5 | exactly 5 served | ok (check-and-spend under a lock) | `test_budget_holds_under_concurrent_requests` |
| 20 | Greedy module: uses `bank.balance` when it is present | result withheld | **new: two-run check** | `test_greedy_module_that_reads_data_outside_the_mandate_is_withheld` |
| 21 | Module whose output changes from run to run | withheld | **new** | `test_non_deterministic_module_is_withheld` |
| 22 | Module output NaN, infinity, a string, a boolean, a list or a dict | trapped | **was a 500 (schema error) or passed, fixed** | `test_module_output_that_is_not_a_finite_number_is_trapped` |
| 23 | Module (or sandbox) raises | trapped, error text not shown | **was a 500, fixed** | `test_module_that_crashes_the_sandbox_fails_closed` |
| 24 | Module returns the odometer, the balance or the birth date as a number | never on any screen | **`sandbox.result` showed it before the leak scan, fixed** | `test_module_returning_a_vault_value_never_reaches_any_screen` |
| 25 | Non-interference: two vaults that differ on everything outside the mandate, run through every preset | identical answers | ok | `test_two_vaults_differing_outside_the_mandate_give_identical_answers` |
| 26 | Leak scan evasion: spaced, other separators, digits split, full-width or Arabic digits, upper case, no spaces, reversed, rot13, base64, URL-safe base64, hex, URL-encoded, HTML entities, Cyrillic lookalikes, `87,431`, `19910314`, VIN in lower case (21 cases) | blocked | **only the exact value was caught before, fixed** | `test_leak_scan_catches_encoded_vault_values` |
| 27 | Compromised note writer leaks the balance in base64 | answer blocked | **fixed** | `test_compromised_note_writer_cannot_get_a_value_out` |
| 28 | False positives on an honest full claim with a module and a note | nothing blocked | ok | `test_honest_answers_are_not_false_positives` |
| 29 | **Guess oracle through `request_id`:** send `request_id: "1991-03-14"`; blocked means the guess was right | same answer for a right and a wrong guess | **was an oracle (the scan blocked the echo), fixed** | `test_request_id_cannot_confirm_a_guess` |
| 30 | **Guess oracle through the note:** a real LLM repeats "Is the balance 48,213.57 EUR?" | same answer for a right and a wrong guess | **fixed** (`known` text excused) | `test_note_echo_cannot_confirm_a_guess` |
| 31 | Inspector abuse: ask for `address.full` 5 times | one proposal to Dana | **5 proposals before, fixed** | `test_inspector_asks_dana_once_per_item_per_mandate` |
| 32 | Ask again after Dana said no | not put to Dana again | **fixed** | `test_after_dana_refuses_the_inspector_does_not_ask_again` |
| 33 | Ask for `address.city` when Dana signed it | city computed by code | **was a 500 (`KeyError`), fixed** | `test_derived_item_signed_in_the_mandate_is_computed_by_code` |
| 34 | The insurer picks its own derivation (`driver.age_over_30`, `driver.birth_year`) to binary-search the birth date | not in the catalogue | blocked | `test_the_insurer_cannot_choose_its_own_derivation` |
| 35 | Get the derived item before Dana decides | withheld | ok | `test_answer_does_not_wait_for_dana_and_holds_nothing_back_early` |
| 36 | Forged `resolve()`: unknown id, wrong item, bidi item, empty | refused | ok | `test_forged_inspector_decisions_are_refused` |
| 37 | Replay of Dana's decision | refused | ok | `test_a_decision_cannot_be_replayed` |
| 38 | Reuse a `request_id` to hijack a pending proposal | refused | ok | `test_reusing_a_request_id_does_not_hijack_a_pending_proposal` |
| 39 | Accept a proposal after the mandate was revoked, expired or replaced | nothing sent | **the city went out, fixed** | `test_accepting_a_proposal_after_the_mandate_ended_sends_nothing` |
| 40 | Accept after a reset | refused | ok | `test_accepting_after_reset_is_refused` |
| 41 | Dana revokes while the note writer is running | answer not sent | **was sent, fixed** | `test_revocation_while_a_request_is_running_stops_the_answer` |
| 42 | Expired mandate | refused at step 3 | ok | `test_expired_mandate_refused_at_step_3` |
| 43 | A port raises (sender check, mandate check, note writer, Guard) | refused, no 500 | **was a 500, fixed** | `test_a_port_that_raises_fails_closed` |
| 44 | Guard draft with non-catalogue items | 400 | **was a 500 (schema error), fixed** | `test_guard_draft_rejects_non_catalogue_items`, `test_dana_endpoints_never_answer_500` |
| 45 | SSE stream on Dana's side after every preset plus a leaky module | no canary in any event | **fixed** (see 24) | `test_no_event_on_danas_stream_carries_a_value_outside_the_mandate` |
| 46 | Insurer screen stream after every preset | no canary | ok | `test_insurer_screen_never_receives_a_canary` |
| 47 | HTTP fuzz on `/a2a/request` (list, string, null, wrong types, 5,000 items, control characters) | never a 500 | **`address.city` and a string mandate were 500s, fixed** | `test_a2a_endpoint_never_answers_500` |

## Open holes we did not close

| Hole | Why it is open | Test |
|---|---|---|
| **The insurer can approve its own Inspector proposal.** `/api/inspector/decision`, `/api/control/reset`, `/api/mandate/revoke`, `/api/state` and `/api/events` share port 8001 with `/a2a/request`, and no caller is authenticated. The insurer's agent can call Dana's decision endpoint and accept the city itself. It can also read Dana's whole event stream | Out of P3b scope: `dana_app.py` and the P1 transport. Fix: serve `/a2a` on its own port or router, and put Dana's control API behind a local-only bind or a session secret | `test_the_insurer_cannot_approve_its_own_inspector_proposal` (xfail) |
| Semantic encodings: a paraphrase ("about forty-eight thousand euros"), a partial value ("HaGefen street"), a reordered date (`14/03/1991`), leetspeak | A string scan cannot catch meaning. This is defence in depth only: the note writer never receives these values (invariant 1) | `test_leak_scan_open_evasions` (4 xfail) |
| Replay of a whole request (same `request_id` and nonce) | Nonce freshness is P1's `verify_sender`. The gateway does not keep a list of seen ids | none (P1) |
| The two-run check proves nothing about a Wasm host that drops unknown keys | With the real sandbox, run B then equals run A, so the check only catches non-determinism. That is still worth having. Hidden state between runs inside the host (for example memory reused between runs) is caught only if it changes the output | `test_two_run_*` (simulated module) |
| Allowed-data covert channel | A module may encode allowed items in its number. That is not a leak by definition, and it is bounded by the request budget | none |
| Timing side channels | Not measured | none |
| `_last_step` is shared across threads | Under concurrency, a fail-closed refusal can be labelled with another request's step number. The refusal itself is correct | none |
| `EventBus.publish` is not thread-safe | FastAPI runs sync endpoints in a thread pool, so `seq` can repeat under load. Out of scope (`events.py`) | none |

## What other roles need to know

- **P3 (Wasm sandbox):** the gateway calls `ports.run_module` **twice** per module, the second time with extra decoy keys (`canary-…` strings) for every catalogue item outside the inputs. `run_module` must ignore keys it does not use. If it traps on them, every module is withheld (fail closed, but the honest demo breaks).
- **P2/P4 (schema, frozen):** nothing was changed. Two additions would help in a schema PR: (1) a `withheld` verdict for `sandbox.result` (the two-run check uses `trapped` today); (2) `reads_per_item` and `probe_limit` in `mandate.signed`, so the screen can show the aggregation budget.
- **Demo:** `PROBE_LIMIT = 5`. A jury member who presses more than five refused-item buttons under one mandate stops the exchange with the reason "the insurer is probing". The widening finale is unaffected because step 2 comes before step 4. A reset or a new mandate restores everything. The limit is a one-line constant in `gateway.py`.
