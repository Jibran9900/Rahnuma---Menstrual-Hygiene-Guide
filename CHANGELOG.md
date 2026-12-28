# Changelog

## 2.6.1 (December 2026)

Fixes from a walk through every menu option and button, in all four languages.

- Period dates menu: the third button said "Agla sabaq" (next lesson) instead of "Agla period kab?". Two texts shared
  one name; the period one is now `c_when`, and a test stops duplicate text names.
- "shukriya", "ok", "theek hai", "khuda hafiz", a 👍 or other emoji no longer get "no answer to this question" (and
  are no longer counted as unanswered on the dashboard). "theek hai" no longer offers the bathing answer. A lone "?"
  shows the menu.
- While the bot waits for her city, a question ("period kab aata hai") or a reply ("shukriya", "haan") is answered
  instead of being saved as her city. "Gulshan e Iqbal Karachi" or "Hyderabad Latifabad" now count as Karachi and
  Hyderabad on the dashboard.
- Bachat: tapping "Baby aa gaya" or "Hospital bag" on an old message after the plan changed no longer marks the
  baby as born.
- WhatsApp: a reaction (👍 on a message) is ignored instead of answered with "I only understand text". Long question
  titles in lists (over 24 characters) end in "…" with the full question underneath, instead of being cut mid word.
  When Meta reports later that a reply could not be delivered (a picture it could not fetch, a number not on the test
  number's list), the server log now says why, with the error code, and /health counts it under send_failed.
- 967 tests.

## 2.6.0 (December 2026)

Company dashboard.

- `/admin`: password protected (REHNUMA_ADMIN_TOKEN, user name admin; off when empty). Women joined, active today, this
  week and in range, how many came back, messages, daily activity (7/30/90 days), Pakistan map by province and district,
  world map by country, stage of life, language, most asked questions, danger alerts by district, and every woman by code
  with search, filters and CSV download. Locks for 15 minutes after 10 wrong passwords; no-store, no framing, nothing
  loaded from outside the server.
- The bot now keeps the country of her dialling code (never the number) and one activity row per woman per day
  (`visits`), both erased with DELETE and by the automatic deletion. Older databases get the new column on start.
- 16 more cities recognised when she types where she lives (Gujranwala, Sialkot, Bahawalpur, Gwadar, Gilgit and others).
- Map outlines from Natural Earth (public domain), built by tools/build_map.py. 940 tests.

## 2.5.0 (December 2026)

From the outside review of 2.4.0 (8/10).

- The 5 gaps it found are fixed: passive suicidal wording ("I don't want to be here anymore", "sab khatam kar doon"),
  newborn "feels very hot", swelling "phool gaya", Urdu "جلد پیلی", and "period nahi dekha" with pain.
- Rules rebuilt from parts rather than single phrases, then checked on new wordings written before each fix
  (rules alone caught 11/30, 10/25, 19/30 and 11/20 of those batches before the fixes; all are now caught and in the
  test set). Added: indirect self-harm (wishing not to exist, being a burden, "jaan le loon", cutting), newborn cord
  infection, grunting and chest in-drawing, swollen belly and green vomit, "aag jaisa garam"; weeks of pregnancy
  ("32 hafte"); vision spots and "roshni chubhti"; violence "by my husband", threats, locking in; feeling no kicks.
- Everyday uses stay calm: "garam kapre", "khana khatam", "phone gayab", "garmi ke jhatke" (hot flushes), "kitne
  ghante mein pad badlein", and questions asking whether something is normal. Every knowledge base question is tested
  to stay calm.
- AI safety check (only when REHNUMA_AI_KEY is set): when the rules find no sign in a typed or spoken message, the AI is
  asked for one danger sign key or NONE. If it names one, Rehnuma sends that sign's fixed, doctor-vetted message (never
  AI text). Logged as "danger_ai". This is the "two checks, alert if either fires" design from the 2.1 review.
- Low mood still gets a kind fixed line and the helpline when the postpartum answer is not approved yet.
- tools/danger_eval.py: measure the danger check on a CSV of phrases written by Lady Health Workers (with --template
  to make the sheet to hand out).
- Danger test set: 423 phrasings, 182 everyday messages. 912 tests.

## 2.4.0 (December 2026)

Fixes from the outside reviews of 2.1.0 (6/10) and 2.3.1 (7/10).

Safety
- New danger signs, each with its own message: newborn (fever or cold, not feeding, yellow or blue skin, fast breathing,
  very sleepy), possible ectopic pregnancy (missed period with one sided or severe pain; the "period word stays quiet"
  exception no longer applies then), violence at home (Police 15, helpline 1099, Rozan), and "same day" signs with a
  see-a-doctor-today message: high BP, vomiting with nothing staying down, infected stitches, dizziness in pregnancy.
- Pre-eclampsia: "sar phat raha hai" and "head is pounding" count as a headache.
- No false alarms for wording that turns a sign around: "khoon nahi aaya", "no bleeding", "moving a lot". "tap" is no
  longer a fever word. Baby colour words only count about skin, eyes or lips ("peela ghee" is calm).
- Low mood ("udaas rehti hoon", "hopeless", "zindagi se tang") gets the postpartum depression or low mood answer, a
  helpline and the SUKOON check.
- Helplines on by default: REHNUMA_HELPLINE "Rozan 0304-111-1741", new REHNUMA_VIOLENCE_HELPLINE "Insani Huqooq 1099
  (muft) · Police 15". Both checked 6 Dec 2026; re-check before launch.
- Danger test set: 315 phrasings, 124 everyday questions.

Answers
- A word the knowledge base has never seen now stops a "sure" match unless the wording is very close, so "can I have sex
  during pregnancy" no longer gets the food answer.
- A message that names its stage of life (pregnant, after birth, periods) never gets another stage's answer unasked:
  "hamal mein pet dard" now asks which topic instead of sending the period pain answer.
- 10 new answers: sex in pregnancy, white discharge, PCOS, late period and pregnancy test, urine infection, menopause,
  anaemia and iron tablets, ultrasound, miscarriage, family planning. With the 7 new danger messages, 17 entries are
  Pending doctor review (Rehnuma_KB_Review_2.4.0.xlsx). Until approved, the danger signs use the safe fallback message.

AI
- Rules and vetted answers in the system prompt; her message alone in <message> tags.
- Health questions only: anything else gets a fixed "health questions only" line and the menu (the model returns
  OFF_TOPIC). No advice on abortion, contraception methods or religious rulings beyond the vetted answers.
- When AI is on, the welcome message tells her, before she agrees, that her question is sent to Anthropic without her
  name or number. README no longer says no AI writes answers.

Reliability and records
- A message being handled is marked for 10 minutes (inbox.busy_until), so a slow voice note plus AI reply is never
  answered twice. Older databases get the column on start.
- tools/record_vetting.py now needs the doctor's name, PMDC registration number and date, and writes a record of the
  exact wording approved (with hashes and a record SHA-256) plus a printable sheet to sign. --check lists approved
  answers without a signed record.
- 723 tests.

## 2.3.1 (December 2026)

- Every list after the main menu ends with "⬅ Back" (Wapas / واپس), which goes back one screen. Typing "wapas", "back" or "peeche" does the same.
- Replies without their own list (answers, tips) now end with Back and Menu buttons.
- Question lists longer than 9 are split into pages with "➡ More questions", so Back always fits WhatsApp's 10-row limit.
- Going back out of the mood check drops the answers given so far.
- 10 new tests (510 in total).

## 2.3.0 (December 2026)

**Doctor vetting recorded**
- The 41 answers from 2.1.0 (all 16 danger messages included) are recorded as vetted by Swift Hygiene's
  gynaecologist, bound to their current wording (`kb/vetted_2026-12-06.txt`). REHNUMA_APPROVED_ONLY=1 now starts
  and serves them.
- The 26 entries added in 2.2.0 (courses, mood check, a_ppd, a_family) are still **Pending**: send them through the
  review sheet. The mood questions also need the validated Urdu PHQ wording and a psychiatrist's review.
- New `tools/record_vetting.py` records a sign-off made outside the review sheet, for the current wording only.

**Tighter matching**
- An answer is sent unasked only when the match rests on two or more telling words, or the wording is very close to
  a known question. One shared word now asks "did you mean" instead: "mujhe neend nahi aati" no longer gets the
  back-pain answer, while "pregnancy mein neend nahi aati" still does.

**AI replies (optional, REHNUMA_AI_KEY)**
- When the fixed answers do not cover a message, Claude writes a short reply to what she asked, then points her back
  to Rehnuma's topics; the menu (or the "did you mean" options) follows. Off when no key is set.
- Health facts come only from the closest vetted answers, which are put in the prompt; anything else gets "a lady
  doctor can advise best". Danger signs never reach AI. Every AI reply carries a label in her language.
- The AI call runs outside the engine lock, so a slow reply never holds up other women. Errors, refusals and
  timeouts fall back to the fixed "no answer yet" reply. Server-side model fallback is on.
- Her message goes to Anthropic only to answer it; Rehnuma still stores only known keywords from unanswered questions.

## 2.2.0 (December 2026)

The first step of the Rehnuma strategy plan: periods, peace of mind after birth, and money of her own. No existing
answer's wording changed. All 26 new entries are **Pending** doctor review and are not sent while
REHNUMA_APPROVED_ONLY=1 (the default) until approved.

**Menu**
- Three doors: *Mahwari*, *Maa ka sukoon* and *Meri bachat*, plus pregnancy, picture cards, shop and settings. Health
  comes first and the shop is never offered inside health content.

**Courses** (new `lesson:<course>` entries in the knowledge base, reviewed with the same review sheet)
- *Pehla period* (5 lessons for girls), *Maa aur beti* (3 lessons for mothers, with a forward or share link),
  *Sukoon* (6 lessons after birth) and *Paisa Sabaq* (5 money lessons: save first, goals, scams, her own wallet, earning).
- SABAQ lists them. Rehnuma remembers which lesson comes next. Lessons are never picked as answers to questions.

**Postpartum mental health**
- SUKOON: a private 3 question check (two PHQ-2 style questions and one direct question about harm). The score is never
  saved; only a count of "OK", "support suggested" or "urgent" is kept, without her code.
- Score 3 or more: a "your heart is heavy" message, a pointer to her Lady Health Worker or doctor, and the Sukoon course.
  A yes to the harm question goes straight to the self-harm message.
- New answers: postpartum depression (a_ppd) and how family can help (a_family). More phrasings for low mood.
- After answering about low mood, Rehnuma offers the check and the course.
- The menu shows a gentle reminder 10 days to a year after "Baby has arrived", at most once a week and not within 4
  weeks of a check.
- REHNUMA_HELPLINE adds a verified helpline line to the self-harm and mood check messages.
- Self-harm detection widened ("I wish I was dead", "bachay ko kuch kar doon", "بچے کو مار"); 10 new phrasings and 10
  new calm questions in the test set.

**Money**
- New savings goals: children's school and a period budget, beside the birth and the emergency fund. A goal is set by
  a weekly amount (PKR 100, 200 or 300) for 26 weeks. "Naya maqsad" in the Bachat menu, and "Doosra maqsad" when asked
  for a due date.

**Reports**
- The pilot summary counts lessons read by course, mood check results and the new savings goals.

**Fixes**
- The terminal demo stopped answering half way because of the per person limit; the simulator now lifts the limit.

**Before the pilot**
- Doctor review of the 26 new entries. The mood check questions must be replaced by the validated Urdu and Sindhi PHQ
  wording chosen by the clinical partner. The Sukoon lessons are a draft to align with a licensed Thinking Healthy
  Programme adaptation, reviewed by a psychiatrist or clinical psychologist.
- Native Sindhi check of all new text. Verify the helpline number before setting REHNUMA_HELPLINE.
- Mood check reminders outside the 24 hour WhatsApp window need a Meta approved message template (not built yet).
- 49 new tests (474 in all).

## 2.1.0 (December 2026)

Stricter answers, privacy and reliability. No knowledge base answer changed.

**Answers**
- A common word alone ("dard") no longer picks an answer: "ungli mein dard" gets no answer instead of the period pain one.
- When Rehnuma is unsure, she asks which topic is meant, with up to three choices and "None of these".

**Privacy**
- Questions with no answer are saved as known topic words only, never her own sentence, names or numbers.
- The database is encrypted with REHNUMA_DB_KEY (SQLCipher), required in production. An existing plain database is
  encrypted on the first start.
- Automatic deletion: women inactive for REHNUMA_RETENTION_DAYS (default 365) are erased, with old usage records.
- MITAO, "data mitao" and مٹاؤ also start DELETE.

**Reliability**
- Each message is saved before Meta gets its reply and removed only once answered; messages left by a crash or restart
  are retried every minute, up to 3 times.
- Per person limit (15 a minute, 200 a day by default). Danger signs are still answered.
- Voice notes over REHNUMA_VOICE_MAX_MB (default 5) are not downloaded.
- /health checks the database and stuck messages (503 if not healthy). Alerts go to REHNUMA_ALERT_URL, at most one of
  each kind every 10 minutes, with no personal data.

**Danger signs**
- New test set of 208 phrasings across the 15 signs in Roman Urdu, Urdu and English, plus 50 everyday questions that
  must stay calm (tests/data/danger_phrases.json). Patterns widened where it found misses ("swollen", "painful",
  "can't breathe", "won't stop", "thaili toot gayi", "سر میں شدید درد").
- 284 new tests (425 in all).

## 2.0.1 (December 2026)

Safety and reliability fixes from the code review. No knowledge base answer changed.

- Danger signs: now caught when extra words sit in between ("sar mein bohat tez dard"), in English ("baby not moving",
  "my water broke", "I want to die", "I don't want to live"), and for severe tummy pain without a pregnancy word.
  Bad period cramps alone are still not an alarm.
- Safety net: when no answer is found and the message mentions bleeding, pain, fever, fainting or dying, Rehnuma adds a
  short "go to hospital if..." line with 1122 and Edhi 115. This line is new wording for the doctor to review.
- Agent codes must be 8 or more characters in production. Five wrong agent or top up codes lock a phone out for 24 hours.
- Order and top up codes now have 6 digits, and code picking can no longer loop forever (the bot froze after about 9,000
  orders). Old 4 digit codes still work.
- Doctor approved answers only is now the default. Sending unreviewed answers needs REHNUMA_APPROVED_ONLY=0 and
  REHNUMA_ALLOW_UNREVIEWED=1 together, or the server will not start.
- 34 new tests (141 in all).

## 2.0.0 (November 2026)

Rebuilt from the Installation Guide, with the features designed since October.

**Health guide**
- Pregnancy added alongside periods and the forty days after birth: check ups, food, nausea, comfort, birth planning, hospital bag.
- 25 answers and 16 danger sign messages, each in Roman Urdu, Urdu, Sindhi and English (all pending doctor review).
- Danger signs checked first on every message, even before consent, with Rescue 1122 and Edhi 115.
- Picture cards for six danger signs, sent as images, plus a Tasveer menu with all six on one card.
- Sindhi added; replies follow the language she writes in, or the one she picks in LANG.

**Bachat savings (fintech layer)**
- 18 or older only; under 18s keep full health guidance.
- Wallet in her own name through a wallet adapter. Rehnuma never holds or lends money; she approves with her PIN.
- Weekly target from her due date or months pregnant, worked out by a fixed formula (no AI near money).
- Family top up codes, use savings for the hospital bill, savings history, hospital bag checklist, baby has arrived, emergency fund.
- Privacy for shared phones: amounts hidden as PKR •••• and a neutral first line.

**Kamfit and Neatex in the chat**
- Order with cash to her community agent or from her Bachat wallet; she collects with an order code.

**Agent Hisaab**
- Agents switch on with AGENT and their code, log sales by text or voice note, confirm each entry, see the week's totals and their district's open orders, and close orders with DONE.

**Safety and operations**
- Doctor approval is tied to the exact wording (content hash); edited answers stop being sent until reviewed again.
- Unapproved danger messages fall back to a minimal "go to hospital, call 1122" message.
- Meta webhook retries are de-duplicated; phone numbers are never stored; DELETE erases everything.
- 107 automated tests.
