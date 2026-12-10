# Admin Dashboard

## Documents
- Upload
- Validate
- Process
- Reindex
- Activate/deactivate
- View metadata
- View ingestion errors

## Operations
- View service health
- View ingestion jobs
- View feedback
- View aggregate usage/latency

## Conversation Audit & Model Improvement
- View all user chat conversations with search, pagination, and feedback filtering (All / 👍 Positive / 👎 Negative / None)
- Inspect full conversation dialogue threads including user questions, AI responses, model metadata, and retrieved source citations
- Promote verified, high-quality question-and-answer pairs directly into ChromaDB `verified_exemplars` collection to dynamically boost model accuracy and retrieval performance
- Export conversation logs for offline fine-tuning and benchmark evaluation
- Prune/delete test or spam conversations

Access to user conversations requires authorization via `X-Admin-Key`.


## Hostel Interest & Regional Insights (Dec 2026, docs/74)

At the top of Admin > Leads: unique hostel-interested students, from Telangana, other states / UTs, Outside India,
states represented, not provided and the state completion rate; a schematic tile map of India (select a tile to
filter the leads), the top states and Telangana vs out-of-state, for the last 7 or 30 days, all time or custom dates.
The leads table shows each lead's home state and hostel interest (with their times); filters for home state, hostel
interest and dates apply to the table and to Export CSV, which has the four new columns.

## Language & Regional Insights (Dec 2026, docs/75)

Admin > Leads, under the hostel section: students who chose a language, chatting students without a choice, students
who chatted, preference changes; preferred languages (chosen) beside languages detected in messages (automatic),
reply script (English letters vs native), mode (adapt vs locked), preference changes and their source, reply
languages per day (top three + Other, table view, hover values), language by home state with search; filters for
7 / 30 days / all time / custom dates, language and home state; CSV export. Only database rows are shown: nothing is
estimated or filled in. The leads table shows the chosen language and script with its date, and the detected
language labelled as detected; a Preferred Language filter reaches the list and the CSV. Language is never used to
infer ethnicity, religion, culture or admission suitability.
