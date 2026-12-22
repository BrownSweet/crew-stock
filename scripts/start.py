"""一键启动本地 API、Worker、Collector 与 Vite 前端；Ctrl+C 优雅停止。"""

import argparse
import os
import signal
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8896)
    parser.add_argument("--web-port", type=int, default=5178)
    args = parser.parse_args()
    for port in (args.api_port, args.web_port):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(f"端口 {port} 已占用，请更换端口。") from None
    if not (ROOT / ".env").is_file():
        raise SystemExit("请先运行 uv sync 和 uv run python scripts/init_env.py，并配置 MySQL。")

    subprocess.run(["uv", "run", "--frozen", "zhangzui", "db-upgrade"], cwd=ROOT, check=True)
    env = {
        **os.environ,
        "API_PORT": str(args.api_port),
        "API_HOST": "127.0.0.1",
        "VITE_API_PROXY_TARGET": f"http://127.0.0.1:{args.api_port}",
    }
    children = []
    try:
        for command in [
            ["uv", "run", "--frozen", "zhangzui", "api"],
            ["uv", "run", "--frozen", "zhangzui", "worker", "--queue", "all"],
            ["uv", "run", "--frozen", "zhangzui", "collector"],
            ["pnpm", "--dir", "web", "dev", "--port", str(args.web_port), "--strictPort"],
        ]:
            children.append(subprocess.Popen(command, cwd=ROOT, env=env, start_new_session=True))
        print(
            f"张嘴本地工作台：http://localhost:{args.web_port}（API/Worker/Collector/Web 已启动；Ctrl+C 停止）",
            flush=True,
        )
        while all(proc.poll() is None for proc in children):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for proc in reversed(children):
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
        for proc in children:
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()


if __name__ == "__main__":
    main()
