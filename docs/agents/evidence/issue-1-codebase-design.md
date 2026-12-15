# KezekAI Issue #1 — Codebase design evidence report

Recommendation: Deepen Reservation eligibility in backend/app/booking.py using Agent 1’s two-operation interface. Let the module return either Available Starts for a day or eligible employees for one start. It should own the scheduling rules shared by public availability, Booking creation, confirmation, and reassignment. PostgreSQL’s overlap constraint remains authoritative when a caller writes a Reservation. booking.py · PostgreSQL constraint

This is a read-only review of checkout f9a710e on feature/1-agent-skills. The review used the project instructions, README, SPEC, PLAN, PROGRESS, both Issue #1 evidence documents, and all three requested codebase-design skill files. The owner chose a universal first version before customer interviews, and the project has no validated beachhead segment. The proposed glossary supplies draft terminology only. AGENTS.md · README.md · PLAN.md · Domain modeling review · Proposed glossary

## 1. Three deepening opportunities

| Candidate | Existing code evidence | What the deepened module would own |
|---|---|---|
| 1. Reservation eligibility — selected | The public route combines Service Qualifications with per-employee starts and deduplicates them. reservations.candidates repeats that composition to check one start. workflow.choices passes in a saved Booking and its ID for self-exclusion. The per-employee module already owns the grid and overlap rules, while callers still assemble eligibility. Public availability · Creation candidates · Workflow choices | Qualification lookup, schedule intersection, buffered overlap, result ordering, and the choice of timing source for new and saved Reservations. |
| 2. Booking Quote to Booking Snapshot | catalog.quote returns a SimpleNamespace. The public route spreads vars(q) into its response. Creation compares the version, queries the Service again for payment terms, spreads a filtered set of quote fields into Booking, and copies Add-ons separately. Quote construction · Public response · Checkout and snapshot | Explicit projections for quote display and snapshot persistence, including which fields participate in the version. Whether deposit changes invalidate a quote is an open policy question. |
| 3. Booking and Job commands | workflow.py already owns transitions, but the command interface still asks callers to acquire and pass different combinations of scoped rows. Admin cancellation passes a locked Booking. Customer cancellation finds and locks its own Booking in the route. Employee advancement locates and rechecks the assigned Booking and Job under locks in another route. Admin cancellation · Customer cancellation · Employee advancement · Workflow writes | Command-specific scoped loading and lock order, alongside receipt replay, coupled transitions, and event writes. This has a broader verification surface because authorization, payment state, and concurrency interact. |

Reservation eligibility is the strongest candidate because three caller paths already need the same answer in two shapes. Deepening it removes real caller work and concentrates a change to scheduling rules in one implementation. The seam can stay read-only, with the existing commands retaining ownership of writes and workflow decisions. Scheduling rules · Reservation write

## 2. Problem space, constraints, and dependencies

- Timing and ordering. A start must be strictly in the future in Asia/Almaty. The 15-minute grid starts at the intersection of active Business and employee hours. Duration plus one Service Buffer must fit through closing. Reservations are half-open, so one can begin when another’s buffer ends. Day results are unique and chronological. Exact-start candidates follow employee UUID order. booking.py · team.py
- Timing source and scope. Preview and creation use a server-calculated Booking Quote. Workflow uses the Booking Snapshot’s stored duration and buffer, the saved start, and current hours and Service Qualifications, excluding only that Booking’s own Reservation. Qualifications and hours are Business-scoped. Blocking Reservations are keyed by employee across Businesses, matching the write constraint. Public output contains starts only. Public availability · Workflow choices · Occupancy lookup · Overlap constraint
- Ordering of reads and writes. Keep eligibility advisory. Creation retains checkout, receipt replay, and the savepoint retry for the named overlap constraint. Workflow retains authorization, status and payment gates, locks, and writes. Keep Payment Hold expiration at its current call sites and in its current order, since expiration can commit mutations. Creation · Confirmation and reassignment · Payment Hold expiration

| Dependency category | Application at this seam |
|---|---|
| In-process | Local date conversion, clock reads, shift intersection, grid and interval calculation, and result projection. These need no adapter. |
| Local-substitutable | PostgreSQL reads through the caller’s SQLAlchemy session. Use the repository’s isolated PostgreSQL test database. Keep SQL inside the implementation and reuse team.qualified, which publication also calls. |
| Remote but owned / True external | Neither category is needed for eligibility. Freedom Pay and WhatsApp belong to other flows. Eligibility needs no network port or adapter. |

Dependency categories and seam discipline · PostgreSQL test fixture · Team publication

The illustrative sketch shared before delegation captured the two query shapes.

starts = eligibility.available_starts(business, service_id, quote, day)
employees = eligibility.eligible_employees(
    business, booking.service_id, booking, booking.start_at,
    exclude_booking_id=booking.id,
)

## 3. Design It Twice — independent execution results

Three sub-agents ran in parallel with fresh contexts, separate briefs, and the same source and vocabulary references. All three completed and returned design results. The sketches below summarize their outputs. DESIGN-IT-TWICE.md

### Agent 1 — Minimize the interface

# QuoteTiming exposes duration_minutes and buffer_minutes.
# QuotedStart holds a service ID, aware start, and Booking Quote timing.
# EligibleEmployee holds an ID and a name.

def available_starts(
    db: Session, *, business_id: UUID, service_id: UUID,
    day: date, quote: QuoteTiming,
) -> tuple[datetime, ...]: ...

def eligible_employees(
    db: Session, *, business_id: UUID, selection: QuotedStart | Booking,
) -> Iterator[EligibleEmployee]: ...

starts = available_starts(db, business_id=b.id, service_id=service_id, day=day, quote=q)
employees = eligible_employees(
    db, business_id=b.id, selection=QuotedStart(service_id, starts_at, q),
)
saved_booking_employees = eligible_employees(db, business_id=b.id, selection=booking)

- Invariants and error modes. Day results are sorted and unique. Exact-start results are lazy and UUID-ordered, and the caller consumes them within its live session. A saved Booking supplies its own timing, Service ID, and exclusion ID. A mismatched Business or naive start is a programming error. Ordinary unavailability yields an empty result. Database errors propagate, and callers retain HTTP error mapping.
- Hidden implementation and dependencies. A shared per-employee evaluator owns qualification traversal, shift intersection, grid calculation, buffered overlap, and projection. It retains the current occupancy query and lazy evaluation after any savepoint conflict. The module uses the existing session and local PostgreSQL fixture, with no new adapter.
- Trade-offs. Two operations cover the three caller paths. The saved branch couples the interface to the Booking model, and the lazy iterator carries a session-lifetime requirement. Grid · Creation retry · Workflow choices

### Agent 2 — Maximize flexibility

# Closed, typed requests with two result shapes.
def evaluate(self, query: StartsOn) -> tuple[datetime, ...]: ...
def evaluate(self, query: EmployeesFor) -> Iterator[EligibleEmployee]: ...

reader = ReservationEligibility(db, business_id=b.id)
source = QuotedService(service_id, q)
starts = reader.evaluate(StartsOn(source, day))
employees = reader.evaluate(EmployeesFor(AtQuotedStart(source, starts_at)))
saved_booking_employees = reader.evaluate(EmployeesFor(ForSavedBooking(booking)))

- Invariants and error modes. EmployeesFor takes a quoted start or a scoped saved Booking. The saved form derives its timing and excludes itself. The proposed only_employees option intersects a supplied subset with current qualifications. An invalid internal request raises ValueError, ordinary unavailability returns an empty result, and database errors propagate. Exact results are lazy, ordered, and session-bound.
- Hidden implementation and dependencies. The implementation dispatches the closed request family, shares qualification and interval evaluation, and controls projection. It accepts the caller’s session and a clock callable for deterministic checks. The same PostgreSQL implementation serves production and the test database, with no new adapter.
- Trade-offs. Typed requests let future callers compose timing sources and result shapes. The current callers would learn several request types, two evaluation modes, and an optional employee subset with no established caller requirement. The agent proposed keeping existing read timing in the first extraction and evaluating batching separately. Current read timing · Qualification ordering

### Agent 3 — Optimize for the most common caller

def available_starts(
    db: Session, business_id: UUID, service_id: UUID,
    quote: BookingQuoteTiming, day: date,
) -> list[AvailableStart]: ...

def employees_for_new_reservation(
    db: Session, business_id: UUID, service_id: UUID,
    quote: BookingQuoteTiming, starts_at: datetime,
) -> Iterator[User]: ...

def employees_for_booking(db: Session, booking: Booking) -> Iterator[User]: ...

slots = available_starts(db, b.id, service_id, q, day)
employees = employees_for_new_reservation(db, b.id, service_id, q, starts_at)
saved_booking_employees = employees_for_booking(db, booking)

- Invariants and error modes. Public results are unique, chronological {"starts_at": ...} records. Exact-start calls require an aware timestamp. Candidate iterators preserve UUID order and live-session evaluation. The saved operation derives Business, Service, timing, and self-exclusion from the authorized Booking. Empty results express ineligibility, database errors propagate, and callers retain their existing validation and HTTP errors.
- Hidden implementation and dependencies. All operations share qualification, schedule, grid, and overlap logic. The daily projection also builds the public slots shape. The module borrows the SQLAlchemy session and uses local PostgreSQL in tests, with no new adapter.
- Trade-offs. Public availability becomes a direct assignment. The UI requests it when a customer selects a Service and uses its quote version and selected start at submission. This supports the default call by workflow, with actual traffic frequency unknown. The design adds a third operation, couples the day result to the route’s response shape, and exposes ORM User objects to exact-start callers. Public booking UI · Public response

## 4. Comparison and recommendation

| Criterion | Agent 1 — Two operations | Agent 2 — Typed requests | Agent 3 — Public default |
|---|---|---|---|
| Depth | High. Two operations hide the complete eligibility calculation. | Shared implementation is deep. Request composition adds interface knowledge. | High for public availability. Exact-start use spans two separate operations. |
| Leverage | All current callers get the projection they need. | Highest if future callers need additional query combinations. | Highest for the public route’s direct slots assignment. |
| Locality | Scheduling rules and saved-Booking self-exclusion live together. Route serialization stays with its caller. | Rules live together, with request validation and projection dispatch added to the implementation. | Saved-Booking interpretation lives together. Public response shape enters the scheduling module. |
| Seam placement | Two read operations above qualification and per-employee evaluation. | One evaluation operation with a closed request family and two result modes. | Three caller-shaped operations, including an HTTP-shaped result. |
| Deletion test | Qualification traversal, scheduling rules, and snapshot handling reappear across callers. | The same rules reappear. Optional request composition is the part current callers can lose with little cost. | The same rules reappear. The public route also resumes shaping its slot records. |
| Interface test surface | Two operations, with day, quoted-start, and saved-Booking cases. | Request variants, projection modes, and subset semantics add cases. | Three operations and a public response shape, with similar exact-start cases across two operations. |

Choose Agent 1. It gives the existing callers leverage with the smallest interface they need to learn. A caller with a saved Booking cannot forget to exclude that Booking or accidentally substitute current catalog timing. Returning timestamps and employee IDs/names gives the routes enough information to build their existing responses. The live-session iterator is a real constraint, and it preserves the creator’s ability to evaluate the next employee after a savepoint conflict. Prefer deepening booking.py in place and reusing team.qualified. Keep publication’s separate readiness check with the team module. Codebase Design vocabulary and principles · Current lazy evaluation · Publication

## 5. Testing strategy

The interface is the test surface. Exercise both proposed operations against the isolated PostgreSQL fixture. Assert returned starts and employee IDs. Keep existing route and command tests for authorization, HTTP responses, side effects, and concurrency. Apply replace, don’t layer to any tests that target per-employee helper internals once equivalent behavior is covered through the deepened module’s interface. Deepening test strategy · Test fixture

| Test surface | Coverage to keep or add |
|---|---|
| Available Starts | Keep existing deduplication and exact-close coverage. Add an off-quarter effective opening to prove the grid is anchored to the shift intersection. Test strictly future starts, missing shifts or qualifications, and a buffer that touches the next Reservation. Existing slot tests |
| Eligible employees | Cover UUID order, Business-scoped qualifications and hours, same-employee conflicts across Businesses, and blocking versus released Booking statuses. Verify saved timing after a catalog edit and that self-exclusion skips only the saved Booking. Existing access tests · Existing confirmation test |
| Write and route behavior | Keep one- versus two-employee concurrent creation, receipt replay, stale-quote behavior, and reassignment versus employee start. Add a PostgreSQL test that reaches the named overlap constraint if exercising savepoint fallback is an acceptance criterion. The existing same-Business race verifies the outcome, while the Business lock can serialize requests before they reach the constraint. Reservation tests · Reassignment race · Business lock |
| Integration with existing callers | Retain the Payment Hold expiry and confirmation-gate tests, plus the OpenAPI contract checks, to catch changes in call ordering or response shape. Payment gate and expiry tests · Contract tests |

A focused future run from backend/, with the isolated test database configured, is python -m pytest -q tests/test_slots.py tests/test_reserve.py tests/test_confirm.py tests/test_reassign.py tests/test_access.py tests/test_payments.py tests/test_contract.py.

## 6. Verification and limitations

- Checks performed. git rev-parse --short HEAD returned f9a710e. git --no-optional-locks status --short --branch showed the same pre-existing modified and untracked paths before and after review. git diff --check exited 0 with no output. This review made no file changes, commits, pushes, or GitHub updates. It used no credentials or secret stores.
- Evidence scope. The live Issue #1 and runtime behavior were outside this local review. Runtime tests were not run. README and SPEC describe payments as pending, while the checkout contains payment handling and PROGRESS records earlier test-provider verification. The design accounts for the code present in this checkout. Live Freedom Pay and WhatsApp delivery were unverified in this review. README.md · SPEC.md · PROGRESS.md
- Compatibility and open policy. Keep the current occupancy prefilter and saved timing source in the initial extraction. Characterize older rows before changing either. Migration 005_snapshot permits pre-existing rows that lack snapshot duration, and widening the occupancy query can change results for legacy buffers. The draft’s questions about schedule and qualification edits, late payments, deposit changes, personal Bookings, and reassignment notices remain open. Occupancy prefilter · Snapshot migration · Open policy questions