import os
import sys
import tempfile
from pathlib import Path

# Tests never call paid APIs or the network.
os.environ.update({
    "OFFLINE": "true",
    "GEMINI_API_KEY": "",
    "GROQ_API_KEY": "",
    "TAVILY_API_KEY": "",
    "VIRUSTOTAL_API_KEY": "",
    "RATE_LIMIT_PER_10MIN": "0",
    "DATABASE_URL": f"sqlite:///{tempfile.gettempdir()}/interncheck_test_{os.getpid()}.db",
})
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
