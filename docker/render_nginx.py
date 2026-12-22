"""渲染与 Vite VITE_BASE_PATH 一致的 Nginx 路由前缀配置。"""

import re
import sys
from pathlib import Path


def normalize(value: str) -> str:
    value = value.strip() or "/"
    if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/?", value):
        raise ValueError("VITE_BASE_PATH 必须是 / 或 /zhangzui/ 等绝对路径")
    base = value if value.endswith("/") else value + "/"
    if base == "/healthz/":
        raise ValueError("healthz 是保留路径")
    return base


def render(template: str, value: str) -> str:
    base = normalize(value)
    entry = "" if base == "/" else f"location = {base[:-1]} {{ return 308 {base}$is_args$args; }}"
    rewrite = "" if base == "/" else f"rewrite ^{base}(.*)$ /$1 break;"
    return template.replace("__BASE__", base).replace("__ENTRY__", entry).replace("__REWRITE__", rewrite)


if __name__ == "__main__":
    Path(sys.argv[3]).write_text(render(Path(sys.argv[2]).read_text(), sys.argv[1]))
