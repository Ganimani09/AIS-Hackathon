# Agentic Architecture (AI-Завуч)



[Image of AI agent architecture diagram]


## What autonomy means
* **Fully Autonomous:** The agent independently monitors communication channels, aggregates routine data (e.g., daily attendance and cafeteria food requests), and routes standard infrastructure incidents (e.g., broken desks) without human intervention.
* **Assisted Autonomy (Human-in-the-Loop):** For high-stakes operations like generating legal reports or modifying the master school schedule, the agent acts as a co-pilot. It prepares documents, suggests smart substitutions for sick teachers, and waits for the Principal's final approval.

## What the agent loop is
1. **Listen:** Continuously poll the Telegram/WhatsApp bot webhook and the Web-Dashboard for text or voice inputs.
2. **Think (LLM/CSP routing):** * Classify intent: Is this a routine report, a task assignment, a schedule disruption, or a legal document request?
   * Extract entities: Identify specific teachers, rooms, classes, or required variables.
3. **Act:** Update the PostgreSQL/Firebase database, push a notification to a specific staff member, or trigger the Constraint Satisfaction Problem (CSP) scheduling engine.

## What actions are allowed and forbidden
### Allowed
* Parse informal "dirty" text (e.g., "1А - 25 детей, 2 болеют") into structured JSON.
* Split complex voice commands into atomic sub-tasks and assign them to different staff members.
* Suggest available teachers for substitution based on matching qualifications and available "windows".

### Forbidden
* Overriding hard schedule constraints (e.g., exceeding room capacity or assigning a teacher beyond their load limits to prevent burnout).
* Generating final legal documents without asking the Principal clarifying questions to fill in missing details.
* Saving manual Drag-and-Drop schedule changes if they create a room or teacher conflict.