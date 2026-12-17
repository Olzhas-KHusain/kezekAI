# KezekAI domain modeling review · Issue #1

The booking flow has three distinct lifecycles: Booking, Job, and Payment Attempt. The most consequential unresolved rules are whether a payment can be accepted after its hold deadline, whether a changed deposit requires the customer to review the quote again, and what happens to an existing booking when its employee’s schedule or qualifications change.

This review uses the local Issue #1 snapshot and the repository’s workstream description. The live GitHub issue was unavailable. The universal first version was the owner’s decision, and the project records zero interviews at implementation start and no validated beachhead segment. git ls-files and a workspace search found neither GLOSSARY.md nor GLOSSARY-MAP.md. Issue #1 snapshot · PLAN.md:26 · AGENTS.md:5 · AGENTS.md:9–11

## Existing concepts and relationships

| Area | What the checkout models |
|---|---|
| Business and access | A Business owns its catalog and schedules. A Business Membership links a user account to that business. Owner registration creates the Business, an admin account, and its membership. An admin can also be the person making a personal booking in their own Business, while keeping the admin account role. A setup template supplies editable starting configuration. onboarding.py:34–62 · models.py:78–109 · api/bookings.py:18–44 · SPEC.md:37 |
| Catalog and qualifications | A Business has many Services, and a Service can have many Add-ons. Service Qualification links an employee member to a Service in the same Business. Availability checks qualification for the base Service. Selected Add-ons contribute price and minutes to the quote. models.py:112–149 · 004_team.py:11–19 · team.py:45–59 · catalog.py:41–84 |
| Availability and reservation | An Available Start is a public, deduplicated start time backed by at least one eligible employee. The service and its buffer must fit within both weekly schedules in Asia/Almaty. A submitted Booking reserves exactly one employee over [start_at, end_at + buffer). PostgreSQL prevents overlapping requested or confirmed Bookings for that employee. The Booking also stores a Booking Snapshot, with the fulfillment address taken from the Business profile for a visit or from the customer for a callout. api/public.py:41–64 · booking.py:8–32 · booking.py:57–77 · reservations.py:71–105 · 001_base.py:145–163 |
| Booking and work | A requested Booking has a reservation and no Job. Confirmation creates exactly one assigned Job. Reassignment updates the reserved employee and the assignee on that same Job. Starting work moves the Job to in_progress while the Booking stays confirmed. Completing the Job completes both. Cancellation before work starts cancels an existing assigned Job and releases the reservation. SPEC.md:48–60 · workflow.py:60–100 · workflow.py:103–142 · models.py:308–325 |
| Booking and payment | A Booking stores the required upfront amount, payment status, and any hold deadline separately from its booking status. It can have multiple Payment Attempts over time, with at most one open attempt at a time. A successful payment removes the payment gate on admin confirmation. 011_payments.py:40–50 · 011_payments.py:71–105 · payments.py:265–288 · workflow.py:60–81 |

## Proposed glossary

### KezekAI scheduling and fulfillment

Businesses offer services, customers book them, and employees fulfill confirmed bookings. The _Avoid_ lines identify overloaded terms to avoid when referring to that specific concept. These definitions are proposals for team review.

#### Language

Business
The service provider that owns a catalog, schedules, and Bookings.
Avoid: Venue as a general synonym, since the provider may travel to the customer. SPEC.md:33–37

Business Membership
A user account’s relationship to a Business, carrying their role within that business.
Avoid: Account, owner account as a synonym for membership. models.py:97–109

Booking Customer
The person listed as the customer on a Booking, including an administrator who books personally in their own Business.
Avoid: customer role when referring to the person on a booking. SPEC.md:71–73 · api/bookings.py:18–44

Service
A Business offering with a base price, base duration, and Service Buffer.
Avoid: Job, booking. models.py:112–137

Add-on
An optional component of one Service, with independent nonnegative increments to price and duration.
Avoid: Extra service when referring to an option attached to a service. SPEC.md:75 · schemas.py:44–47

Service Qualification
A Business’s designation that an employee can perform a particular Service.
Avoid: Assignment, which implies a specific job. team.py:7–33

Service Buffer
The time following service delivery that counts toward the employee’s Reservation and sits outside the customer-facing service duration.
Avoid: Extra service minutes, payment hold. SPEC.md:41–44

Available Start
A selectable start time when at least one qualified employee can accommodate the chosen Service, Add-ons, and Service Buffer.
Avoid: Reserved slot, appointment. api/public.py:41–64

Booking Quote
The server’s current calculation of price and duration for a selected Service and Add-ons.
Avoid: Confirmed price, reservation. catalog.py:72–84 · SPEC.md:45–46

Booking
The record of a Booking Customer’s request for one Service at a particular time, from submission through confirmation, cancellation, or completion.
Avoid: Order, job, request as the name for every lifecycle stage. SPEC.md:48–60

Booking Snapshot
The service and add-on details, price, duration, buffer, fulfillment mode, and fulfillment address saved when a Booking is submitted.
Avoid: Current catalog details, business address when referring to the stored fulfillment address. DATA_MODEL.md:23–26

Reservation
The allocation of one employee’s time to a Booking, from its start through the end of the Service Buffer.
Avoid: Available slot, job assignment, payment hold. SPEC.md:43–46

Job
The work record created when a Booking is confirmed, with one assigned employee and its own fulfillment status.
Avoid: Booking, reservation. workflow.py:74–81 · workflow.py:127–142

Payment Hold
The deadline-bound Reservation for a Booking awaiting a required upfront payment.
Avoid: Service buffer, confirmed booking. reservations.py:59–88 · payments.py:57–95

Payment Attempt
One provider payment record for a Booking, with an outcome tracked separately from the Booking and Job.
Avoid: Booking status, paid booking when referring to an individual attempt. models.py:277–305

## Concrete edge cases

| Scenario | Observed rule or open behavior |
|---|---|
| A two-hour visit starts at 10:00, with a 15-minute buffer. One schedule ends at 12:14 and the other at 12:30. | 10:00 is unavailable. If both schedules extend to at least 12:15, it fits exactly. A subsequent reservation can begin at 12:15 if it meets its own availability rules. booking.py:57–76 · test_slots.py:21–39 |
| Two customers submit the same displayed start at once. | With one eligible employee, one booking succeeds and the other gets 409. With two eligible employees, both can succeed with different reservations. The repository has a test for both capacity cases. reservations.py:71–105 · test_reserve.py:52–67 |
| An add-on costs 2,000 ₸ and adds zero minutes. The owner changes it after the customer opens the form. | Zero minutes is valid. A retired selection can require a fresh quote at submission. An existing Booking retains the add-on name, price, and minutes saved at submission. schemas.py:44–47 · catalog.py:53–79 · reservations.py:56–58 · reservations.py:93–101 |
| The admin tries to reassign a Job at the same moment the original employee starts it. | If reassignment wins, the original employee loses access and their start returns 404. If starting wins, reassignment returns 409. api/employee.py:72–93 · test_reassign.py:26–44 |
| The owner removes tomorrow’s shift after taking a booking, or its scheduled start passes before work begins. | The schedule update commits without checking affected bookings. Confirmation and reassignment recalculate eligibility from current schedules and require a future start. The assigned employee’s start command checks the assignment and job state and has no start-time check. This can leave a request unconfirmable or an assigned Job startable after its scheduled time. api/admin.py:209–259 · workflow.py:48–56 · booking.py:69–76 · workflow.py:127–142 |
| A successful payment notification arrives just after the deadline, before any request has processed expiry. | The result handler checks the stored pending states without comparing the deadline. It can mark the Booking paid while the stored hold is still pending. If expiry already ran, the handler rejects that attempt. payments.py:57–95 · payments.py:259–288 |
| The owner makes a personal booking for a service requiring a deposit. | The admin booking path skips calculation of required payment. The reservation is created with zero due and payment_status=none. The personal-booking decision describes who can book and cancel. It leaves the payment treatment unspecified. SPEC.md:71–73 · reservations.py:59–88 |

## Documentation and code discrepancies

1. Payment implementation status and cancellation actors. The README, SPEC, PLAN, and AGENTS describe payments as absent or pending. The checkout contains payment persistence, a payment gate on confirmation, and system cancellation of unpaid holds. System cancellation extends the SPEC’s customer/admin cancellation table. PROGRESS.md records implementation and test-provider verification and says live Freedom Pay was unverified. README.md:27 · SPEC.md:50–60 · SPEC.md:69 · PLAN.md:110 · AGENTS.md:30 · payments.py:57–95 · workflow.py:70–78 · PROGRESS.md:78–84
2. Add-on minimums. The original data-model table says add-ons have positive price and duration increments. The later owner amendment, the data-model appendix, API validation, and migration 009 allow zero independently for either field. The later rule aligns with the checkout. DATA_MODEL.md:13 · DATA_MODEL.md:46–48 · SPEC.md:75 · schemas.py:44–47 · 009_flexible_addons.py:8–9
3. Quote changes. The payment plan says catalog changes should invalidate the prior quote. The quote version omits payment mode and deposit amount. Checkout calculates those after verifying the version, so a deposit-only edit can change the amount due on submission without requiring a fresh quote. docs/plans/payments.md:18–20 · catalog.py:72–84 · reservations.py:56–70
4. Late payment and refund handling. The payment plan cautions against rejecting a successful result merely because its booking was cancelled, citing possible provider-triggered refunds. The handler returns rejected for a successful result whose attempt or Booking is no longer pending. Its docstring describes a conditional provider refund. This review did not verify provider behavior. docs/plans/payments.md:10 · docs/plans/payments.md:23–27 · payments.py:204–216 · payments.py:259–269 · api/payments.py:20–26
5. Reassignment notices. The architecture says reassignment creates no repeat notification. The workflow records a distinct reassigned event on a real employee change, and the WhatsApp adapter can queue a customer notice for that event. Replaying the same command has no new effect. The wording needs to distinguish a second confirmation notice from a separate reassignment notice. ARCHITECTURE.md:32–34 · workflow.py:85–100 · notices.py:26–56
6. Where assignment consistency is enforced. The data model calls for tenant-scoped relationships and matching reservation and Job assignee at commit. The migrations enforce the tenant pair on Booking → membership and Job → Booking. The Job’s assignee references the user independently. Matching the two employee IDs is maintained by the workflow writes. DATA_MODEL.md:27–29 · 005_snapshot.py:18–20 · 006_history.py:14–16 · 001_base.py:178–190 · workflow.py:74–78 · workflow.py:91–99

## Decisions for the team to confirm

1. Payment deadline. Which timestamp decides whether a payment was on time: the provider’s payment timestamp, receipt of its result, or another agreed event? If the slot has already been released, what outcome should the customer and admin see? payments.py:63–95 · payments.py:259–288
2. Payment terms shown at checkout. Should changing payment mode or deposit amount require the customer to review and accept a fresh quote even when price and duration stay the same? catalog.py:72–84 · reservations.py:56–70
3. Owner personal bookings. Is the current exemption from required online payment intentional for an admin booking in their own business? SPEC.md:69–73 · reservations.py:59–88
4. Changes after reservation. When an edited shift or removed qualification affects a requested or confirmed Booking, should the edit be blocked, should the existing assignment remain valid, or should the admin explicitly resolve the affected Booking? May an assigned Job start after its scheduled time? api/admin.py:209–259 · team.py:7–33 · workflow.py:48–56 · workflow.py:127–142
5. Reassignment notice. Should a real change of assignee trigger a distinct customer notice, as the adapter currently allows? ARCHITECTURE.md:32–33 · notices.py:35–52

The glossary and policy questions remain open for confirmation. This was a read-only review of documents, code, migrations, and existing test cases. Runtime tests were not run. No files were modified, committed, or pushed.
ыы