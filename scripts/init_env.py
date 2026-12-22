"""生成本地 .env（包含随机 Fernet 密钥与 BOOTSTRAP_TOKEN），不打印密钥到终端。"""

import argparse
import os
from pathlib import Path
from secrets import token_urlsafe

from cryptography.fernet import Fernet


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=".env")
    args = parser.parse_args()
    path = Path(args.output)
    template = Path(__file__).resolve().parents[1] / ".env.example"
    content = template.read_text()
    content = content.replace("REPLACE_WITH_FERNET_KEY", Fernet.generate_key().decode())
    content = content.replace("REPLACE_WITH_BOOTSTRAP_TOKEN", token_urlsafe(32))
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as stream:
        stream.write(content)
    print(f"已创建 {path}（权限 600）。请编辑 MySQL 参数，初始化管理员凭证位于该文件内。")


if __name__ == "__main__":
    main()
