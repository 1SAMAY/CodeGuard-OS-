from __future__ import annotations

import os

import uvicorn

from apps.api.main import app


def main() -> None:
    port = int(os.getenv("CODEGUARD_API_PORT", "8765"))
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=port,
        access_log=False,
        log_config=None,
    )


if __name__ == "__main__":
    main()
