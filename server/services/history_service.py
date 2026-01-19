import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List

from utils.config import config
from utils.logger import logger
from models.history import (
    HistoryListResponse,
    HistoryItem,
    HistoryDetail,
    ApkFileInfo,
    VersionInfo
)


class HistoryService:
    """Service for managing upload history."""

    def __init__(self):
        self.history_file = config.HISTORY_FILE
        self._ensure_history_file()

    def _ensure_history_file(self):
        """Ensure history file exists."""
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.history_file.exists():
            self._write_history([])

    def _read_history(self) -> List[dict]:
        """Read history from file."""
        try:
            if self.history_file.exists():
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Error reading history: {str(e)}", exc_info=True)
        return []

    def _write_history(self, history: List[dict]):
        """Write history to file."""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error writing history: {str(e)}", exc_info=True)

    async def get_history(
        self,
        status: Optional[str] = None,
        track: Optional[str] = None,
        search: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> HistoryListResponse:
        """
        Get upload history with filters.

        Args:
            status: Filter by status (success, error, all)
            track: Filter by track (alpha, beta, production, all)
            search: Search query (version name or APK name)
            from_date: Start date (ISO 8601)
            to_date: End date (ISO 8601)
            limit: Max items to return
            offset: Offset for pagination

        Returns:
            HistoryListResponse
        """
        try:
            history = self._read_history()

            # Convert to HistoryItem objects
            items = []
            for item in history:
                try:
                    timestamp = datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00"))
                    items.append(HistoryItem(
                        id=item["id"],
                        timestamp=timestamp,
                        apkFile=ApkFileInfo(**item["apkFile"]),
                        version=VersionInfo(**item["version"]),
                        track=item["track"],
                        changelog=item.get("changelog"),
                        status=item["status"],
                        rustoreUrl=item.get("rustoreUrl"),
                        notes=item.get("notes")
                    ))
                except Exception as e:
                    logger.warning(f"Error parsing history item: {str(e)}")
                    continue

            # Apply filters
            filtered = items

            if status and status != "all":
                filtered = [i for i in filtered if i.status == status]

            if track and track != "all":
                filtered = [i for i in filtered if i.track.lower() == track.lower()]

            if search:
                search_lower = search.lower()
                filtered = [
                    i for i in filtered
                    if search_lower in i.version.name.lower()
                    or search_lower in i.apkFile.name.lower()
                ]

            if from_date:
                from_dt = datetime.fromisoformat(from_date.replace("Z", "+00:00"))
                filtered = [i for i in filtered if i.timestamp >= from_dt]

            if to_date:
                to_dt = datetime.fromisoformat(to_date.replace("Z", "+00:00"))
                filtered = [i for i in filtered if i.timestamp <= to_dt]

            # Sort by timestamp descending
            filtered.sort(key=lambda x: x.timestamp, reverse=True)

            # Apply pagination
            total = len(filtered)
            paginated = filtered[offset:offset + limit]

            return HistoryListResponse(
                total=total,
                items=paginated
            )

        except Exception as e:
            logger.error(f"Error getting history: {str(e)}", exc_info=True)
            return HistoryListResponse(total=0, items=[])

    async def get_upload_details(self, upload_id: str) -> Optional[HistoryDetail]:
        """
        Get details of a specific upload.

        Args:
            upload_id: Upload ID

        Returns:
            HistoryDetail or None if not found
        """
        try:
            history = self._read_history()

            for item in history:
                if item["id"] == upload_id:
                    return HistoryDetail(
                        id=item["id"],
                        timestamp=datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")),
                        apkFile=ApkFileInfo(**item["apkFile"]),
                        version=VersionInfo(**item["version"]),
                        track=item["track"],
                        changelog=item.get("changelog"),
                        status=item["status"],
                        rustoreUrl=item.get("rustoreUrl"),
                        notes=item.get("notes"),
                        apiResponse=item.get("apiResponse"),
                        error=item.get("error"),
                        gitInfo=item.get("gitInfo")
                    )

            return None

        except Exception as e:
            logger.error(f"Error getting upload details: {str(e)}", exc_info=True)
            return None

    async def add_upload(
        self,
        apk_file: dict,
        version: dict,
        track: str,
        changelog: Optional[str] = None,
        notes: Optional[str] = None,
        rustore_url: Optional[str] = None,
        api_response: Optional[dict] = None,
        error: Optional[dict] = None,
        git_info: Optional[dict] = None
    ) -> str:
        """
        Add upload to history.

        Args:
            apk_file: APK file info dict
            version: Version info dict
            track: Distribution track
            changelog: Changelog text
            notes: Optional notes
            rustore_url: RuStore console URL
            api_response: API response dict
            error: Error dict (if failed)
            git_info: Git info dict

        Returns:
            Upload ID
        """
        try:
            upload_id = str(uuid.uuid4())
            timestamp = datetime.utcnow().isoformat() + "Z"

            # Determine status
            status = "success" if not error else "error"

            upload_record = {
                "id": upload_id,
                "timestamp": timestamp,
                "apkFile": apk_file,
                "version": version,
                "track": track,
                "changelog": changelog,
                "status": status,
                "rustoreUrl": rustore_url,
                "notes": notes,
                "apiResponse": api_response,
                "error": error,
                "gitInfo": git_info
            }

            # Read existing history
            history = self._read_history()

            # Add new record
            history.append(upload_record)

            # Write back
            self._write_history(history)

            logger.info(f"Upload added to history: {upload_id}")

            return upload_id

        except Exception as e:
            logger.error(f"Error adding upload to history: {str(e)}", exc_info=True)
            raise


history_service = HistoryService()
