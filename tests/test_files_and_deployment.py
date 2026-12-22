import importlib.util
from io import BytesIO
from pathlib import Path

import openpyxl
from PIL import Image


def test_file_upload_xlsx_and_image_and_health(admin, configured):
    # Upload Excel file.
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Revenue"
    ws.append(["Quarter", "Revenue_USD_M"])
    ws.append(["Q1", 26044])
    buf = BytesIO()
    wb.save(buf)
    wb.close()

    resp = admin.post(
        "/api/v1/files",
        files={
            "file": (
                "nvda.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert resp.status_code == 201, resp.text
    xlsx_file = resp.json()
    assert xlsx_file["kind"] == "xlsx"
    assert xlsx_file["has_text"] is True
    assert len(xlsx_file["sha256"]) == 64

    # Upload PNG chart image.
    img_buf = BytesIO()
    Image.new("RGB", (64, 64), color=(30, 80, 60)).save(img_buf, format="PNG")
    img_resp = admin.post(
        "/api/v1/files",
        files={"file": ("chart.png", img_buf.getvalue(), "image/png")},
    )
    assert img_resp.status_code == 201
    img_file = img_resp.json()
    assert img_file["kind"] == "image"

    # Fast workflow accepts image; deep workflow rejects image.
    ok_fast = admin.post(
        "/api/v1/runs",
        json={"workflow_id": "fast_signal_extract", "title": "看图快筛", "file_ids": [img_file["id"]]},
    )
    assert ok_fast.status_code == 202
    bad_deep = admin.post(
        "/api/v1/runs",
        json={"workflow_id": "deep_research_brief", "title": "深研传图", "file_ids": [img_file["id"]]},
    )
    assert bad_deep.status_code == 400

    # Health & system config.
    health = admin.get("/api/v1/health").json()
    assert health["ok"] is True
    assert health["crewai"] == "1.15.30"
    cfg = admin.get("/api/v1/system/config").json()
    assert cfg["project_name"] == "张嘴"


def test_nginx_subpath_renderer():
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("render_nginx", root / "docker" / "render_nginx.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    template = (root / "docker" / "nginx.conf.template").read_text()
    rendered = mod.render(template, "/zhangzui/")
    assert "location = /zhangzui { return 308 /zhangzui/$is_args$args; }" in rendered
    assert "location /zhangzui/api/" in rendered
    assert "proxy_cookie_path ~^/$ /zhangzui/;" in rendered
