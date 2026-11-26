"""
Agent Database Adapter: Re-exports persistence functions from backend database layer.
"""
import sys
from pathlib import Path

# Add project root to path if needed
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.database.db import *

