# TrustCheck UI documentation

The web app is a React 18 single-page application built with Vite and served by
FastAPI from `frontend/dist`.

- Source: `frontend/src/`
- Design system: `frontend/src/styles.css`
- Shared layout: `frontend/src/components/Layout.jsx`
- Icons (inline SVG): `frontend/src/components/Icons.jsx`
- Profile panel: `frontend/src/components/ProfilePanel.jsx`
- Screenshots: `docs/screenshots/`

## 1. Design system

- **Palette:** white surfaces, slate text, calm healthcare teal (`#0f766e`) for
  primary actions, amber for "see a doctor soon", red for urgent safety alerts,
  violet for profile/model accents.
- **Typography:** Inter (with system fallbacks), clear size scale, tight
  heading tracking, readable body text at 0.85–1rem.
- **Layout:** consistent card radius (16px), subtle borders and shadows, one
  spacing scale, sticky top bar, responsive grids.
- **Feedback:** skeleton loading cards (`components/Skeleton.jsx`), empty
  states, error alerts with retry where useful, success alerts, and non-blocking
  toast notifications (`components/Toast.jsx`) for save/delete actions.
- **Accessibility:** skip link, `:focus-visible` outlines, labels on inputs,
  `aria-label` on icon buttons, `aria-expanded` on the mobile menu and context
  panel, `role="alert"` on errors and urgent safety banners, 44px+ touch targets
  on mobile, horizontal scroll for wide tables.
- **Motion:** short colour/border transitions only; typing dots and skeleton
  shimmer loop; `prefers-reduced-motion` turns them off.

## 2. Pages

### Landing (`/`)
Hero with the project promise and primary call to action, a conversation
preview, three trust principles, four feature cards, four-step "how it works",
three interaction profile cards, a safety band, a second call to action and the
shared footer. Public navigation shows About, Sign in and Create account.

### Authentication (`/signin`, `/register`)
Split card with a dark brand panel and a form panel. Includes client-side
validation (name, email, password length), password show/hide control, busy
state on the submit button, server error feedback, success feedback, and
redirect to Privacy after registration. If the user is already signed in, the
page shows a link to chat instead of a second login form.

### Chat (`/chat`, `/chat/:id`)
The most detailed page:

- **Left rail:** saved conversation history, active item highlight, "New
  conversation" button, link to full history.
- **Centre:** header, optional context panel (confidence slider, sources,
  source request), safety banner, message list, composer, error/retry state.
- **Right rail:** live interaction profile, rule scores, signals with matched
  words and reasons, disclaimer, trained-model comparison.
- **Messages:** distinct user (teal, right-aligned) and assistant (light,
  left-aligned) bubbles; timestamps; safety lines styled separately inside
  replies; bullet lists; explanation style label; urgent replies get a red-tinted
  bubble and banner.
- **States:** empty state with functional suggestion buttons that fill the
  composer; typing indicator while waiting; "History saving is off" notice;
  missing-terms warning with a link to privacy; retry button after a failed
  send.
- **Keyboard:** Enter sends, Shift+Enter adds a new line; send button is
  labelled for screen readers.

### Trust profile dashboard (`/profile`)
Shows the latest conversation estimate: profile pill, evidence level, rule
confidence, trajectory flag (single turn / stable / changing), rule scores,
contributing signals, reasons, uncertainty explanation and the tentative
communication-preference disclaimer (not a diagnosis or fixed personality
label). Also shows recent profile snapshots from real backend data. When profile
analysis is off or there is no estimate, it shows an honest empty state instead
of placeholder numbers.

### Dashboard (`/dashboard`)
Welcome header with the user's name, four stat cards from `/api/insights`,
three working quick actions, recent conversations from `/api/conversations`,
trust interaction summary, safety notice counts, top signals and recent profile
history table.

### Evaluation (`/evaluation`)
All numbers come from `GET /api/evaluation`, which reads the report files:

- validation set summary cards, category table, false negatives and false
  positives, and the explicit note that run 2 followed fixes to run 1 gaps;
- final held-out set summary (22 fresh cases, 22/22 acceptable range, 13/13
  urgent) with its small, same-author limit;
- adaptive vs static system evaluation card (consistency, stability,
  explainability, uncertainty, safety text preservation, styles 5 vs 1);
- adaptive vs static baseline comparison table;
- safety intervention statistics (override cases, urgent detection, fixed text
  intact, style paragraphs per profile);
- rule-profiler agreement table;
- trained-model accuracy, macro F1, per-class table;
- honest limits and "what this evaluation does not measure".

Each metric has a short plain-language explanation.

### History (`/history`)
List of saved conversations with message count and last update time, Open and
Delete actions, loading state, empty state, error state with retry.

### Privacy and consent (`/privacy`)
Required safety notice acceptance, three optional switches (history, profile
analysis, anonymised research use), "What we collect and why" cards, per
conversation delete, delete all conversations, and delete account with a typed
confirmation (`DELETE`). Registration lands here with a success message.

### About and safety (`/about`)
Explains the problem, the difference, the safety layer, what the project is
not, data and consent, and contact.

## 3. Browser verification (15 December 2026)

We drove the built app in headless Chrome (Playwright) against a running
FastAPI server and checked the real responses:

1. Register with empty fields -> three validation messages shown; password
   toggle changes the field to text; valid registration lands on `/privacy`
   with a success banner. Sign out and sign in: wrong password shows an error,
   correct password opens `/chat`.
2. Accept terms and save settings -> success message.
3. Open `/chat` -> empty state; send a routine message -> assistant reply starts
   with the fixed safety note, tag "General information", URL becomes
   `/chat/<id>`.
4. Send "I have chest pain and I cannot breathe." -> urgent banner "Urgent — get
   help now", matched chest pain and trouble breathing, reply starts with the
   fixed SAFETY ALERT.
5. New conversation -> returns to `/chat` empty state.
6. Dashboard, profile, history, evaluation and about pages all rendered with
   real data (e.g. evaluation showed 38/38 validation in range and 22/22 final
   held-out).
7. Mobile viewport (390x844) for landing and chat: no horizontal overflow;
   mobile menu opens; empty chat heading is visible.
8. No JavaScript page errors. The only console message was the expected 401
   from `/api/auth/me` before sign-in.

Screenshots (full page, desktop 1440x950 and mobile 390x844):

| File | Page |
|------|------|
| `01-landing-desktop.png` | Landing |
| `02-register.png` | Registration |
| `03-privacy.png` | Privacy after registration |
| `04-chat-empty.png` | Empty chat |
| `05-chat-ready.png` | Chat with text typed |
| `06-chat-routine.png` | Routine reply |
| `07-chat-urgent.png` | Urgent safety alert |
| `08-dashboard.png` | Dashboard |
| `09-profile.png` | Trust profile dashboard |
| `10-history.png` | Conversation history |
| `11-evaluation.png` | Evaluation dashboard |
| `12-about.png` | About and safety |
| `13-landing-mobile.png` | Landing (mobile) |
| `14-chat-mobile.png` | Chat (mobile) |
| `15-mobile-menu.png` | Mobile navigation open |

To rerun the app locally:

```bash
.venv/bin/python -m uvicorn backend.main:app --port 8000
# open http://localhost:8000/
```

## 4. Frontend build check

```bash
cd frontend
npm install
npm run build
```

The production build succeeds and writes `frontend/dist/`.
