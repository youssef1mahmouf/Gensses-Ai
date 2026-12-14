# Gensses AI — Modern Research + Coding Agent

This build adds the requested **continuous learning + Google research + shared database** layer.

## What changed

- The whole conversation is stored in `gensses.db`, not just the latest message.
- User memories, conversations, Google research, learned sources and learning runs are all in the **same SQLite database**.
- `Learn Now` searches Google, opens result pages when possible, extracts useful text and stores it with its URL/source.
- Messages containing learning/research intent automatically trigger Google research when `Auto Learn + Google Search` is enabled.
- The assistant can answer later questions from the saved knowledge database.
- Duplicate URLs are updated instead of creating duplicate rows.
- `Allow AI to edit project` lets the model inspect project source files.
- `Auto Apply Edits` lets the coding agent apply model-generated file changes automatically. Every change is backed up and logged first.
- The agent can continue working on its own code while the app is running. After a code edit, restart/refresh the app if the edited Python module was already loaded.

## Google

There are two modes:
1. **Google Programmable Search API**: set `GOOGLE_API_KEY` and `GOOGLE_CX` in `config.py` for the most stable integration.
2. **Public Google Search fallback**: used when those values are empty. Google can change/block automated HTML, so API mode is recommended for long-term reliability.

## Ollama

Install/start Ollama and a model, e.g.:

`ollama pull llama3.2`

Then run:

`python main.py`

## Important

"Auto learning" stores retrieved information automatically, but it does not guarantee that every web page is correct. The database keeps the source URL so learned information can be traced back.

The code-edit permission is separate from web learning. You can allow research while keeping project editing disabled.


## Autonomous feature development

When `Allow AI to edit project` and `Auto Apply Edits` are enabled, requests such as:
- "ضيف خاصية تسجيل الدخول"
- "طور صفحة المنتجات"
- "اعمل نظام بحث"
- "أضف ميزة جديدة"

are treated as implementation tasks. Gensses AI reads the project context, can create new files and modify multiple existing files, applies a backup first, records a change log, runs a validation command, and gets one automatic repair pass when validation fails.

The agent may also modify Gensses AI's own source files if you run the application from that project directory and explicitly enable editing. A restart is required for Python module changes to take effect.
