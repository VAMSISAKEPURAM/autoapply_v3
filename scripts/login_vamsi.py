import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.services.auth_service import login_user, save_active_user_session

success, msg, user, token = login_user("vamsidatascientist7@gmail.com", "Password123!")
if success and user:
    save_active_user_session(user, token)
    print(f"Successfully activated session for {user['email']}")
else:
    print(f"Login failed: {msg}")

