# Solve Intelligence Engineering Challenge

## Objective

You have received a mock-up of a patent reviewing application from a junior colleague. It is incomplete and needs work. Your job is to extend and improve it to a standard you'd be comfortable shipping to production. This means:

- Clean code that is production quality
- Unit tests
- No bugs

After completing the tasks below, add a couple of sentences to the end of this file briefly outlining what improvements you made.

## Docker

Make sure you create a .env file (see .env.example) with the OpenAI API key we have provided.

To build and run the application using Docker, execute the following command:

```
docker-compose up --build
```

## Task 1: Implement Document Versioning

Currently, the user can save a document, but there is no concept of **versioning**. Paying customers have expressed an interest in this and have requested the following:

1. The ability to create new versions
2. The ability to switch between existing versions
3. The ability to make changes to any of the existing versions and save those changes (without creating a new version)

You will need to modify the database model (`app/models.py`), add some API routes (`app/__main__.py`), and update the client-side code accordingly.

## Task 2: Choose One of the Following

Complete **one** of the two options below.

### Option A: AI-Powered Document Editing

Implement a chat interface that allows users to edit the patent document using natural language instructions.

Minimal Requirements:
1. A chat-style UI panel where users can type editing instructions
2. The AI should interpret the instruction and modify the document HTML accordingly
3. Changes should be applied to the editor and visible immediately
4. Support drag-and-drop .txt file upload to the chat to provide additional context for the AI


Example instructions your solution should handle:
- "Make claim 1 bold"
- "Delete claim 3"
- "Add a new dependent claim after claim 2 that specifies the material is glass"
- "Write a background section based on the prior art file I have uploaded"

### Option B: Live Collaboration

Implement real-time collaborative editing so multiple users can work on the same document simultaneously.

Minimal Requirements:
1. Multiple users should be able to view and edit the same document at the same time
2. Changes made by one user should appear in real-time for all other users
3. Show presence indicators (e.g., cursors, user avatars) to indicate where other users are editing
4. Handle conflict resolution gracefully when multiple users edit the same section

## Note
You may use AI (and the API key we have provided) to assist with coding on this task. When we review submissions we will stress test your solution across a range of inputs and common user behaviours, so do consider this when designing your solution. 

If your submission passes our review, the next stage will involve pair programming without AI assistance.

Good luck!

---

## Improvements Made

### Task 1 — Document Versioning
Added a `DocumentVersion` database model with `version_number`, `content`, `label`, and `created_at`. Each document starts with an "Initial version" seeded at startup. Four new REST endpoints handle listing versions, creating a new version, fetching a specific version, and saving edits back to an existing version without incrementing the count. The UI gained a left-sidebar version history panel; users can switch between versions with one click, save edits to the active version, or branch off a new version at any time. Version state is isolated per document.

### Task 2 — AI-Powered Document Editing (Option A)
A collapsible AI Assistant panel on the right lets users type natural-language instructions (e.g. "make claim 1 bold", "delete claim 3", "add a dependent claim after claim 2 specifying the material is glass"). The backend `/ai/edit` endpoint passes the full document HTML plus the instruction to OpenAI's `gpt-4o`, returns the modified HTML, and the editor reflects the change immediately. The panel also supports drag-and-drop `.txt` file upload for additional context (e.g. prior art files), and strips any markdown fences an LLM might accidentally return. The chat input supports `Shift+Enter` for multi-line instructions and `Enter` to send.

### Code Quality & Testing
- 22 unit tests covering document CRUD, all versioning flows (including isolation between documents and the guarantee that saving never creates a new version), and AI-edit logic (including fence-stripping and missing API key handling). Tests use a fully isolated per-test in-memory SQLite database so they are fast, deterministic, and order-independent.
- `datetime.utcnow()` replaced with timezone-aware `datetime.now(timezone.utc)` throughout.
- The `Editor` component no longer carries a redundant `isLoading` boolean that was never shown to the user, and uses the `false` flag on `setContent` to preserve cursor position after AI edits.
- Helper functions (`_require_document`, `_require_version`, `_next_version_number`) were extracted from route handlers to keep them readable and testable.