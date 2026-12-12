# Design Review — KezekAI V1

**Status:** Equivalent UX review using the installed `frontend-design` and brainstorming skills. The screens below are hypotheses, not validated workflow requirements. Tracked in [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10).

## Review findings

- The user currently has no evidence-backed choice between booking, quoting, and field dispatch. Each changes the primary CTA and screen sequence; keep this decision open.
- If schedule coordination is the validated job, the main desktop view should make time, service, owner, and next status visible together. A selected work item can expose details beside the schedule rather than forcing repeated navigation.
- The employee phone view should show only assigned work and the next permitted action, using the server-approved role/status rules.
- A customer-facing flow should avoid implying that a booking is confirmed until the server has atomically accepted availability.
- Guest booking, mobile offline behavior, and language priorities remain open in Q-07/Q-11/Q-12.

## Visual proposal

Use an operational dispatch-board visual language: cool mist work surface, ink-blue navigation, teal for confirmed action, amber for attention, and red only for errors/blocked states. Use a Cyrillic/Kazakh-capable sans family, left-aligned content, a schedule/queue as the dominant structure, and compact details panels. Avoid generic gradients and uniform card grids.

## UX scope cuts

- Do not design every role, vertical, and exception as separate workflows before the target segment is known.
- Do not add decorative analytics that do not help a user take the next action.
- Do not represent an offline edit as saved until server synchronization succeeds.
