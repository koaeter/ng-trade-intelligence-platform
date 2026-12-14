"""Serve the built web workspace from the same origin as the API."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()
WEB_DIST_DIR = Path(__file__).resolve().parents[2] / "apps" / "web" / "dist"


@router.get("/", include_in_schema=False)
def web_index() -> FileResponse:
    index_file = WEB_DIST_DIR / "index.html"
    if not index_file.is_file():
        raise HTTPException(status_code=404, detail="Web application build not found")
    return FileResponse(index_file)


@router.get("/{asset_path:path}", include_in_schema=False)
def web_asset_or_route(asset_path: str) -> FileResponse:
    if asset_path == "health" or asset_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")

    root = WEB_DIST_DIR.resolve()
    requested_file = (root / asset_path).resolve()
    if root not in requested_file.parents:
        raise HTTPException(status_code=404, detail="Not found")
    if requested_file.is_file():
        return FileResponse(requested_file)

    index_file = root / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    raise HTTPException(status_code=404, detail="Web application build not found")
