# Redesign audit — KezekAI

## Product and audience
KezekAI is a scheduling and operations platform for service businesses (salons, clinics, studios, etc.) and their customers. Primary flows: discover services, book a slot, manage bookings, chat, payments.

## Cognitive walkthrough (before)
- Header mixes brand, language/theme switches, navigation links and logout in one row; on mobile it wraps unpredictably.
- Active navigation state is not highlighted consistently.
- No breadcrumbs or back button on nested pages (company profile, booking, chat).
- Empty states exist but are inconsistent.
- Loading uses simple text; no skeleton.
- Focus styles rely on browser defaults; not always visible.
- Many small tap targets (<44px) in lists and headers.
- Forms lack inline validation in some places; errors shown as alerts.

## Findings (sorted by impact)

### High impact
1. Navigation structure and active state are unclear; key actions take 3+ clicks.
2. Visual hierarchy is flat; headings and body text compete.
3. Inconsistent spacing and component styles across pages.
4. Missing loading/empty/error states on several async views.
5. Mobile header overflow and small tap targets.

### Medium impact
6. Form inputs lack autocomplete/inputmode in places.
7. Contrast issues on muted text in light theme.
8. No skip link; semantic landmarks (nav/main) incomplete.
9. Long lists not virtualized.
10. No reduced-motion handling for spinners.

### Low impact
11. Icon-only buttons missing aria-label in a few spots.
12. Inconsistent button sizes.
13. Shadows and borders too subtle.

## Nielsen heuristics
- Visibility of system status: partial (loading text only).
- Match between system and real world: good (Russian UI).
- User control and freedom: weak (no back/breadcrumbs).
- Consistency: weak.
- Error prevention: partial.
- Recognition rather than recall: weak navigation.
- Flexibility: not addressed.
- Aesthetic and minimalist design: partial.
- Help and documentation: not present.

## WCAG AA
- Contrast: muted text (#526d66 on #f5f6ef) ≈ 4.2:1 — below 4.5 for small text. Needs fix.
- Focus: browser default, low visibility.
- Keyboard: most controls are buttons/links, but order not optimized.
- Semantic HTML: landmarks missing in some pages.

## Lighthouse / axe
- Tools not installed in this environment; measurements not taken. Recommend running locally after changes.
" 