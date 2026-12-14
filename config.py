# Gensses AI configuration
OLLAMA_URL = "http://127.0.0.1:11434"
MODEL = "llama3.2"

# Google Search:
# If you have a Google Programmable Search JSON API key + CX, set them here
# or as environment variables GOOGLE_API_KEY / GOOGLE_CX.
GOOGLE_API_KEY = ""
GOOGLE_CX = ""
GOOGLE_SEARCH_ENABLED = True
MAX_SEARCH_RESULTS = 5
MAX_PAGE_CHARS = 12000

# Agent permissions
ALLOW_PROJECT_EDIT = False
AUTO_APPLY_EDITS = False
AUTO_LEARN = True
AUTO_SEARCH_FOR_UNKNOWN = False

# The app stores conversations, memories, learning records and web knowledge
# in one SQLite database: gensses.db
DB_FILE = "gensses.db"
