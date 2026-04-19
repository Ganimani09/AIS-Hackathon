# Implementation Plan



## Tables (Database Schema)
* `Employees`: Stores the mock dataset of 20 staff members, including their roles, subject qualifications, and weekly load limits.
* `Rooms`: Stores room numbers, specific types (e.g., lab, gym), and maximum capacities.
* `Schedule`: The active matrix mapping classes, teachers, rooms, and time slots.
* `Tasks`: Logs generated incidents, assigned owners, and completion status.

## Endpoints
* `POST /webhook/bot`: Ingests messages from the Telegram/WhatsApp interface.
* `POST /api/nlp/parse`: Sends raw chat text or transcribed voice to the LLM (OpenAI/Claude) for entity extraction and task splitting.
* `POST /api/schedule/substitute`: Triggers the dynamic scheduling engine to find a replacement for a sick teacher.
* `POST /api/rag/draft`: Queries the vector database (Prize #76, 110, 130) to construct legal reports.

## Admin Controls (Web-Dashboard)
* **Heatmap View:** A visual grid highlighting overworked teachers or schedule bottlenecks in red.
* **Drag-and-Drop Editor:** Allows the Principal to manually move lessons. Must feature strict front-end validation that flashes red and rejects the move if a conflict occurs.

## Fallback paths if integrations fail
* **LLM Parsing Failure:** If the Voice-to-Task LLM fails to structure a command, default to posting the raw transcribed text to the dashboard for manual human assignment.
* **WhatsApp API Issues:** Use a Telegram bot as the primary fallback for the MVP, as permitted by the technical requirements.
* **CSP Timeout:** If the algorithmic engine cannot resolve a complex cross-class "Ribbon" schedule perfectly, it must output a partial schedule and highlight the remaining conflicts on the dashboard.

## MVP vs nice-to-have
* **MVP (Focus here):** Telegram bot integration, NLP parsing for the 09:00 AM 180-portion cafeteria summary, Voice-to-Task splitting, basic Smart Substitution for a single sick teacher, and RAG generation for one specific report type.
* **Nice-to-have:** Full WhatsApp integration, complex leveling of 75 students into 4 simultaneous English groups (Ribbons), and comprehensive RAG coverage of all legal documents.

## Rules like “never break the demo”
* **Deterministic State:** Pre-load the exact `JSON/CSV` mock data provided in the hackathon brief. Do not use dynamic or random data generation during the pitch.
* **Hardcoded Triggers:** Ensure the phrase "Учитель математики Аскар заболел" (Math teacher Askar is sick) perfectly triggers the substitution loop every single time without LLM hallucinations.
* **Bounded Conversations:** The Bureaucratic RAG agent is limited to asking a maximum of two clarifying questions before generating the draft to ensure the live demo remains fast and punchy.