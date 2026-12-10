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
