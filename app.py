"""作用：兼容从仓库根目录启动 Flask 后端应用。"""

from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parent / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402


if __name__ == "__main__":
    runtime_config = app.config["RUNTIME_CONFIG"]
    app.run(
        host=runtime_config.host,
        port=runtime_config.port,
        debug=runtime_config.debug,
    )
