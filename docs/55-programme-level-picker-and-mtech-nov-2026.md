# 55 — UG/PG-first programme picker, M.Tech specialisations, fee chip after a switch (v4.19.1, 30 Nov 2026)

From a live chat (Mahesh): Explore → UG → Check my eligibility → B.Tech CSE → TSBIE → passed out → 963/1000 → MPC →
typed "M.Tech" → "Fee and scholarship for my marks".

## What went wrong, and why
| Seen | Cause |
| --- | --- |
| "M.Tech" was answered as **M.Tech Computer Science & Engineering** | `fees.clean_program_name("mtech")` returned that name. M.Tech has ten specialisations under one fee (fee circular). |
| The fee chip went back to **B.Tech CSE** | Typing "M.Tech" set `active_program = mtech`, but the chip read the dialogue's programme (B.Tech CSE, left by the eligibility check) before `active_program`. |
| It asked the **board** again, though TSBIE and 963/1000 were known | Going from M.Tech (PG) back to B.Tech CSE (UG) counted as a level switch, and the switch removed the 12th-class details from the profile for that turn. |
| "Calculate my scholarship" listed MBA between B.Tech and BBA | One mixed programme card. |

## Change
* **Programme names:** `fees.specialisations(key)` reads the specialisations from the fee-circular name;
  `fees.named_specialisation` finds the one a student named. M.Tech / M.Sc are "M.Tech" / "M.Sc" unless one is named
  ("M.Tech (VLSI)"). When a typed message names M.Tech or M.Sc without a specialisation, the model is given the official
  list as a verified fact and asked to name them and ask which one (no fixed reply).
* **Fee chip:** the programme the student named last (`active_program`) wins; a model-answered turn that names a
  programme also updates the dialogue's programme.
* **Level switch:** the student's 12th-class record and degree percentage stay in the profile. Only the open intake step
  is reset. A PG fee still uses only the degree percentage (`fees.pg_degree_percent` never takes 12th marks when a
  board or UG programme is on file). Back to a UG programme, the board and marks are reused, not asked again.
* **Picker:** the programme step asks **Undergraduate (UG)** or **Postgraduate (PG)** first
  (`card_service.build_counsellor_level_card`, a `counsellor_choice` card), then
  `build_counsellor_program_card(level=...)` lists only that level (UG: B.Tech CSE, AI & Robotics, ECE, Mech/Civil/EEE,
  B.Sc Agriculture, BBA, BCA, B.Des; PG: MBA, MBA Agri-Business, MCA, M.Tech, M.Sc), tuition from the fee data. A
  request that already names the level ("…for PG") skips the question. The affordability flow's card is the level card.
* The card's AI & Robotics button now sends "B.Tech AI & Robotics (Artificial Intelligence & Robotics)", which resolves to
  the programme (the old "B.Tech in Artificial Intelligence & Robotics" did not). "M.Tech CSE" chips are now "M.Tech".

No schema, API or frontend change (the level card uses the existing `counsellor_choice` card).

## Tests
`tests/test_v419_programme_level_picker.py`: names and specialisations; every card button resolves to a programme of
its level with the fee-data tuition; UG/PG first then the level's list; PG → M.Tech → degree percentage, no board;
PG → UG reuses TSBIE and marks; UG → PG never uses 12th marks; Mahesh's whole chat (the model sees the M.Tech
specialisations, the chip asks the M.Tech degree percentage, the board is never asked, the profile keeps TSBIE and
963/1000).

## Checked on the real model (30 Nov 2026)
* Mahesh's chat: "M.Tech" → eligibility plus the specialisation list; the chip → "For **M.Tech**… what percentage did you
  score in your degree?"; profile keeps TSBIE and 96.3%.
* Calculate my scholarship → UG/PG → Postgraduate → PG list → M.Tech → 82% → 25% scholarship, ₹75,000 a year.

## Known, not changed here
A typed "Calculate my scholarship for B.Tech CSE" with no 12th marks on file is answered by the model with the standard
fee (0% scholarship) rather than starting the guided steps (model-first routing of typed messages).
