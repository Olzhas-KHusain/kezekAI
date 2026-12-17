# KezekAI Scheduling and Fulfillment

This glossary describes the business concepts used in
KezekAI for service booking, scheduling, fulfillment,
and payments.

Status: Proposed glossary for team review.
Based on existing implementation and the domain modeling
review for Issue #1. Unresolved business policies are
not treated as approved requirements.

## Language

### Business and Access

**Business**:
A service provider that owns a catalog, schedules,
and **Bookings**.
_Avoid_: Venue, location

**Business Membership**:
A user account's relationship to a **Business**,
including its role within that business.
_Avoid_: Account, owner account

**Booking Customer**:
The person listed as the customer on a **Booking**,
including an administrator making a personal booking.
_Avoid_: Customer role, account

### Service Catalog

**Service**:
A **Business** offering with a base price, duration,
and **Service Buffer**.
_Avoid_: Job, booking

**Add-on**:
An optional component of a **Service** with independent
nonnegative price and duration increments.
_Avoid_: Extra service

**Service Qualification**:
A **Business** designation that an employee can
perform a particular **Service**.
_Avoid_: Assignment

**Service Buffer**:
The time following service delivery that forms part
of the employee's **Reservation** but is outside
the customer-facing service duration.
_Avoid_: Extra service minutes, payment hold

### Booking and Scheduling

**Available Start**:
A selectable start time when at least one qualified
employee can accommodate the selected **Service**,
**Add-ons**, and **Service Buffer**.
_Avoid_: Reserved slot, appointment

**Booking Quote**:
The current calculation of price and duration for
a selected **Service** and **Add-ons**.
_Avoid_: Confirmed price, reservation

**Booking**:
A record of a **Booking Customer** requesting a
**Service** at a particular time, from submission
through confirmation, cancellation, or completion.
_Avoid_: Order, job

**Booking Snapshot**:
The service details, selected add-ons, price, duration,
buffer, fulfillment mode, and fulfillment address
recorded when a **Booking** is submitted.
_Avoid_: Current catalog details, business address

**Reservation**:
The allocation of one employee's time to a **Booking**,
including its **Service Buffer**.
_Avoid_: Available slot, job assignment, payment hold

### Fulfillment

**Job**:
The work record associated with a confirmed **Booking**,
with one assigned employee and its own fulfillment status.
_Avoid_: Booking, reservation

### Payments

**Payment Hold**:
A deadline-bound **Reservation** for a **Booking**
awaiting a required upfront payment.
_Avoid_: Service buffer, confirmed booking

**Payment Attempt**:
An individual provider payment record associated
with a **Booking**, with its own payment outcome.
_Avoid_: Booking status, paid booking

## Unresolved Business Policies

The following decisions remain open:

- Acceptance of payments after the hold deadline.
- Quote invalidation when deposit requirements change.
- Payment exemptions for administrator personal bookings.
- Schedule and qualification changes affecting existing bookings.
- Customer notifications after employee reassignment.

These questions require separate business decisions.
This glossary does not introduce new business rules.

## Evidence

- [Domain Modeling Review](issue-1-domain-modeling.md)
- [Project Specification](../../../SPEC.md)
- [Project Progress](../../../PROGRESS.md)

Skill: domain-modeling
Issue: #1
Date: 2026-12-15
Status: Draft; pending team approval.