Issue #1 — Agent Browser QA Evidence

Environment

* Date: 2026-12-15
* Project: KezekAI
* Target: https://kezekai.kz
* Branch: feature/1-agent-skills
* Skill: agent-browser
* Source: https://github.com/vercel-labs/agent-browser
* CLI version: 0.45.1
* Chrome version: 159.0.8154.59
* Platform: macOS ARM64
* Browser session: kezek-qa-0e5e58dd8b94
* Mobile emulation: iPhone 14

Objective

Demonstrate practical usage of the agent-browser skill through public website smoke testing, navigation testing, search and filter interaction, and mobile responsive verification.

Skill Usage

The original SKILL.md and the installed CLI core guide were loaded before browser testing.

The testing workflow used an isolated browser session, accessibility snapshots, element references, semantic locators, device emulation, DOM measurements, and screenshot evidence.

Test Results

ID	Test	Observed result	Status
QA-01	Homepage loading	Homepage opened successfully	PASS
QA-02	URL verification	Correct production URL	PASS
QA-03	Page title	KezekAI — запись и расписание	PASS
QA-04	City selection	Almaty selected successfully	PASS
QA-05	Search input	Стрижка entered successfully	PASS
QA-06	Search submission	Search button clicked successfully	PASS
QA-07	Empty search state	Empty-results message displayed	PASS
QA-08	Pagination	Previous and next buttons disabled for empty results	PASS
QA-09	Category selection	Красота и уход selected successfully	PASS
QA-10	Account navigation	Navigated to /account	PASS
QA-11	Login form	Email, password, and login controls present	PASS
QA-12	Mobile homepage	Main interactive elements present	PASS
QA-13	Mobile horizontal overflow	No horizontal overflow detected	PASS
QA-14	Mobile account navigation	Account page and login controls present	PASS
QA-15	Screenshot capture	Three screenshots saved successfully	PASS

Mobile Responsive Verification

* Device emulation: iPhone 14
* Viewport width: 390 CSS pixels
* Document width: 390 CSS pixels
* Horizontal overflow: false

The homepage fits the emulated mobile viewport without horizontal overflow.

Screenshot Evidence

* Desktop search
* Mobile homepage
* Mobile account page

Findings and Limitations

No functional failures were observed in the tested public UI interactions.

The search for Стрижка in Almaty returned no services. The application displayed an appropriate empty-results message. Successful retrieval of existing services was not verified.

Mobile testing was performed using browser emulation rather than a physical iPhone.

Authentication, registration submission, booking creation, payments, geolocation, and authenticated business operations were outside the test scope.

No credentials were entered, no real bookings were created, and no payments were initiated.

Conclusion

All 15 scoped smoke checks passed.

The agent-browser skill was directly exercised against the deployed KezekAI public interface. The recorded observations and three screenshots provide practical usage evidence for Issue #1.

These results represent a limited public UI smoke test, not comprehensive application QA.