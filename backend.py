"""El sistema en el que corre: Linux o Windows."""
import sys

if sys.platform == "win32":
    from backend_windows import *  # noqa: F403
else:
    from backend_linux import *  # noqa: F403
