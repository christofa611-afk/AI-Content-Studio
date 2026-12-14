"""Read-only publishing library for the wildlife project.

Publishing is intentionally handled by Buffer after human approval. This router
does not publish directly to social networks.
"""
from fastapi import APIRouter
import glob
import json
import os

router = APIRouter()


@router.get("/library")
def get_publishing_library():
    """List existing workspace renders for review; never uploads or publishes."""
    workspace_dir = "workspace"
    if not os.path.exists(workspace_dir):
        return {"projects": []}

    try:
        folders = sorted(
            os.listdir(workspace_dir),
            key=lambda name: os.path.getctime(os.path.join(workspace_dir, name)),
            reverse=True,
        )
    except OSError:
        folders = os.listdir(workspace_dir)

    projects = []
    for folder in folders:
        folder_path = os.path.join(workspace_dir, folder)
        if not os.path.isdir(folder_path) or folder == "tools_output":
            continue

        video_file = next(
            (
                os.path.join(folder_path, candidate)
                for candidate in (
                    "final_podcast.mp4",
                    "final_podcast_video.mp4",
                    "master_render.mp4",
                    "final_director.mp4",
                )
                if os.path.exists(os.path.join(folder_path, candidate))
            ),
            None,
        )
        if not video_file:
            clips = glob.glob(os.path.join(folder_path, "Final_*.mp4"))
            video_file = clips[0] if clips else None
        if not video_file:
            continue

        seo_data = {
            "title": folder.replace("_", " ").title(),
            "description": "",
            "tags": "",
        }
        seo_json_path = os.path.join(folder_path, "seo_metadata.json")
        if os.path.exists(seo_json_path):
            try:
                with open(seo_json_path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                seo_data["title"] = data.get("title", seo_data["title"])
                seo_data["description"] = data.get("description", "")
                tags = data.get("tags", [])
                seo_data["tags"] = ", ".join(tags) if isinstance(tags, list) else str(tags)
            except (OSError, ValueError, TypeError):
                pass

        timestamps_path = os.path.join(folder_path, "timestamps.txt")
        if os.path.exists(timestamps_path):
            try:
                with open(timestamps_path, "r", encoding="utf-8") as handle:
                    timestamps = handle.read()
                seo_data["description"] += (
                    f"\n\n{timestamps}" if seo_data["description"] else timestamps
                )
            except OSError:
                pass

        projects.append({
            "id": folder,
            "name": seo_data["title"] or folder.replace("_", " ").title(),
            "path": folder_path.replace("\\", "/"),
            "video_path": video_file.replace("\\", "/"),
            "seo": seo_data,
        })

    return {"projects": projects}
