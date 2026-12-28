# Rehnuma (رہنما) version 2

A WhatsApp health guide for periods, pregnancy and the forty days after birth, in Roman Urdu, Urdu, Sindhi and English,
with short courses (first period, mother and daughter, peace of mind after birth, money basics), a private mood check
after birth, **Bachat** savings in her own wallet, Kamfit and Neatex orders, and **Agent Hisaab** for community agents.
Built by Swift Hygiene Industry (Pvt.) Ltd. Questions: info@swift-industries.com

Setup is in the **Rehnuma Installation Guide**. The short version:

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q                    # 967 tests should pass
python3 -m rehnuma.simulate --demo      # watch a sample conversation
python3 -m rehnuma.simulate             # chat yourself
uvicorn rehnuma.app:app --host 0.0.0.0 --port $PORT
```

## What she can type

| Message | What happens |
|---|---|
| salam | Welcome and consent, then city or district, then the menu |
| MENU | Main menu with three doors: *Mahwari* (questions, First period course, Mother and daughter, period dates), *Maa ka sukoon* (questions, mood check, Peace of mind course) and *Meri bachat* (Bachat, Money lessons); plus pregnancy, picture cards, Kamfit and Neatex, language and privacy |
| SUKOON | Private 3 question mood check after birth: the score is never saved |
| SABAQ | List of courses; each lesson takes a minute |
| any question, typed or a voice note | Doctor reviewed answer in her language |
| PERIOD, PERIOD 12-11-2026, NEXT | Log a period start; predict the next one |
| BACHAT | Savings in her own wallet: for the birth, children's school, her period budget or an emergency fund |
| pads | Order Kamfit or Neatex, collect from her community agent |
| DIKHAO | Show her balance when amounts are hidden |
| LANG | Choose Roman Urdu, اردو, سنڌي or English |
| DELETE or MITAO | Erase everything about her |
| TOPUP RB123456 1000 | A family member adds to her savings (from any phone) |
| AGENT HYD7Q4M9X2P, ORDERS, DONE R102345 | Community agents: switch on Agent Hisaab, see and close orders |

## Settings (environment variables)

| Variable | Purpose |
|---|---|
| WHATSAPP_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_APP_SECRET, WHATSAPP_VERIFY_TOKEN, GRAPH_API_VERSION | Meta WhatsApp Cloud API |
| REHNUMA_SALT | 40+ random characters; never change it |
| REHNUMA_DB | /data/rehnuma.db on the Railway volume |
| REHNUMA_APPROVED_ONLY | 1 by default: only doctor approved answers are sent. 0 also needs REHNUMA_ALLOW_UNREVIEWED=1 (test servers only) |
| REHNUMA_PUBLIC_URL | New: server address, so picture cards and product photos go out as images |
| REHNUMA_AGENT_CODES | Agent codes and districts, e.g. HYD7Q4M9X2P:Hyderabad. 8+ random characters each |
| REHNUMA_WALLET | New: `demo` (no real money) until a wallet partner is connected |
| REHNUMA_WHISPER_MODEL, REHNUMA_VOICE_LANG | Voice notes (optional) |
| REHNUMA_DB_KEY | 32+ random characters; encrypts the database. Required in production. Keep a safe copy |
| REHNUMA_RETENTION_DAYS | Erase women inactive this long, and old usage records (default 365) |
| REHNUMA_RATE_PER_MINUTE, REHNUMA_RATE_PER_DAY | Per person message limits (default 15 and 200) |
| REHNUMA_VOICE_MAX_MB | Largest voice note to transcribe (default 5) |
| REHNUMA_ALERT_URL | Optional chat webhook for alerts |
| REHNUMA_HELPLINE | Mental health helpline, shown after the self-harm and low mood messages and with mood check results. Default `Rozan 0304-111-1741` (checked 6 Dec 2026; re-check before launch). Empty: not shown |
| REHNUMA_VIOLENCE_HELPLINE | New in 2.4: shown with the violence message. Default `Insani Huqooq 1099 (muft) · Police 15`. Empty: not shown |
| REHNUMA_BOT_NUMBER | Rehnuma's WhatsApp number (digits) for the "send to your daughter" link |
| REHNUMA_AI_KEY | New in 2.3: an Anthropic API key. Turns on short AI replies to health questions the fixed answers miss. Empty: off. Get legal sign-off first: her question is sent to Anthropic |
| REHNUMA_AI_MODEL | New in 2.3: model for AI replies (default `claude-opus-5-5`) |
| REHNUMA_ADMIN_TOKEN | New in 2.6: password for the company dashboard at `/admin` (24 or more random characters). Empty: dashboard off |

Prices are in `kb/products.json` and suggested savings goals in `kb/delivery_costs.json`. Both hold demo figures: replace
them before the pilot.

## Company dashboard (new in 2.6)

Open `https://<your server>/admin`, user name `admin`, password `REHNUMA_ADMIN_TOKEN`. It shows how many women joined and
were active (a woman is active on a day she sends a message: WhatsApp has no login), daily activity for 7, 30 or 90 days,
a Pakistan map by province and district, a world map by country, stage of life, language, most asked questions, danger
alerts by district, and a searchable table of every woman by her code, with a CSV download.

Where she is comes from two things only: the city or district she types when she joins, and the country of her phone's
dialling code (worked out before the number becomes a code; a Pakistani mobile number does not show a city). The bot
keeps one activity row per woman per day; it is erased with DELETE and by the automatic deletion. The page shows no
names, numbers or messages, hides savings for women who turned on privacy, loads nothing from outside the server, and
locks for 15 minutes after 10 wrong passwords. Share the password only with staff who need it, and only over HTTPS.

To change the page: edit `tools/dashboard/page.tpl.html`, run `python -m tools.build_dashboard`, commit
`rehnuma/admin/index.html`. `python -m tools.build_dashboard --demo demo.html` makes a version with made-up users.

## How it stays safe

- Danger signs are checked first on every message, before anything else, and point to hospital, Rescue 1122 and Edhi 115.
  Since 2.4 this covers newborn danger signs, possible ectopic pregnancy, pre-eclampsia, violence at home (with Police 15
  and helpline 1099), and same-day problems (high BP, vomiting with nothing staying down, infected stitches, dizziness in
  pregnancy) with their own "see a doctor today, go now if..." message. Wording that turns a sign around ("khoon nahi
  aaya", "moving a lot") does not raise an alarm. Low mood gets the postpartum depression answer, a helpline and the
  SUKOON check.
- Answers come only from `kb/knowledge_base.json`. In pilot mode only doctor approved wording is sent; edit an answer and
  it stops being sent until it is reviewed again (`tools/export_review_sheet.py`, then `tools/import_review.py`).
- Doctor approved answers and danger messages are fixed text. AI is off by default. With REHNUMA_AI_KEY set, questions the
  fixed answers miss get a short AI reply that: answers health questions only (anything else gets a fixed line and the
  menu); may use health facts only from the closest approved answers; keeps its rules in the system prompt with her
  message alone in `<message>` tags; is labelled "AI answer: not checked by a doctor"; and falls back to the fixed reply
  on any failure. The welcome message tells her before she agrees that her question is sent to Anthropic, without her
  name or number. AI never touches money: savings targets use a fixed formula; agents confirm every sales entry.
- Rehnuma never holds or lends money. Bachat talks to her wallet through `rehnuma/wallet.py`; a real wallet partner
  implements the same methods, with every payment approved by her PIN in the partner's app.
- Phone numbers are never stored (salted one way codes), except for the few seconds a message waits in the encrypted
  inbox. Reports merge districts with fewer than 5 women.
- The database is encrypted (SQLCipher). Questions Rehnuma cannot answer are kept as known topic words only, never her
  sentence. Inactive women are erased automatically.
- Every message is saved before Meta is told it arrived, and retried after a crash. A message being handled is marked
  for 10 minutes, so a slow voice note plus AI reply is never answered twice. `/health` returns 503 if the
  database is down or a message is stuck, and alerts go to REHNUMA_ALERT_URL.
- Danger signs are tested against 423 phrasings and 182 everyday messages in `tests/data/danger_phrases.json`. These
  were written by developers and reviewers, not by women or clinicians. On new wordings the rules alone caught about
  55 to 70% before each round of fixes, so before the pilot collect 100+ real phrasings from Lady Health Workers and
  measure with `tools/danger_eval.py phrases.csv` (`--template` makes the sheet).
- With REHNUMA_AI_KEY set, a second danger check runs beside the rules: the AI only names a sign key (or NONE) and
  Rehnuma sends that sign's fixed message. Either check raising an alarm is enough.
- Doctor sign-off: `tools/record_vetting.py --doctor "..." --reg <PMDC no.> --date ...` approves answers for their exact
  wording and writes `kb/vetting_records/<date>_<reg>.json` (decision, wording and hash per answer, record SHA-256) plus a
  printable sheet for the doctor to sign. `--check` lists approved answers with no signed record. The 2.3.0 vetting
  (`kb/vetted_2026-12-06.txt`) has no signed record yet: re-record it with the doctor's name and PMDC number.

## Folder layout

```
rehnuma/            the bot: app.py (webhook), engine.py (conversation), kb.py, danger.py, lang.py, texts.py,
                    wallet.py, agent.py, whatsapp.py, voice.py, simulate.py, static/ (picture cards, product photos),
                    dashboard.py + geo.py + admin/ (company dashboard)
kb/                 knowledge_base.json, products.json, delivery_costs.json
tools/              export_review_sheet.py, import_review.py, needs_map.py, build_dashboard.py, build_map.py
tests/              pytest suite
```

## Not in this version

- Weekly WhatsApp reminders: sending first needs Meta approved message templates and her stored, consented number.
- A live wallet partner: `REHNUMA_WALLET=demo` simulates the wallet until an agreement and API access are in place.
- Spoken replies: answers are text, with picture cards for danger signs.
