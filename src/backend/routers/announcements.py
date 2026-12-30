"""
Announcements endpoints for the High School Management System API
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, Optional, List
from datetime import datetime
from bson import ObjectId

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """
    Get all currently active announcements.
    Active announcements are those where:
    - If start_date is set, today >= start_date
    - If end_date is set, today <= end_date
    """
    today = datetime.now().strftime("%Y-%m-%d")

    query = {
        "$and": [
            {"$or": [{"start_date": {"$lte": today}}, {"start_date": None}]},
            {"$or": [{"end_date": {"$gte": today}}, {"end_date": None}]}
        ]
    }

    announcements = []
    for ann in announcements_collection.find(query):
        ann["_id"] = str(ann["_id"])
        announcements.append(ann)

    return announcements


@router.get("/admin/all", response_model=List[Dict[str, Any]])
def get_all_announcements(username: Optional[str] = Query(None)) -> List[Dict[str, Any]]:
    """
    Get all announcements (for admin panel).
    Requires authentication as a teacher/admin.
    """
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    announcements = []
    for ann in announcements_collection.find():
        ann["_id"] = str(ann["_id"])
        announcements.append(ann)

    return announcements


@router.post("/admin", response_model=Dict[str, Any])
def create_announcement(
    title: str,
    message: str,
    end_date: str,
    start_date: Optional[str] = None,
    priority: Optional[str] = "medium",
    username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Create a new announcement.
    Requires authentication as a teacher/admin.
    
    - title: Announcement title
    - message: Announcement message
    - end_date: Expiration date (YYYY-MM-DD format, required)
    - start_date: Start date (YYYY-MM-DD format, optional)
    - priority: Priority level (low, medium, high)
    """
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    # Validate dates
    if end_date:
        try:
            datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400, detail="end_date must be in YYYY-MM-DD format")

    if start_date:
        try:
            datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400, detail="start_date must be in YYYY-MM-DD format")

    announcement = {
        "title": title,
        "message": message,
        "start_date": start_date,
        "end_date": end_date,
        "priority": priority,
        "created_by": username,
        "created_at": datetime.now().isoformat()
    }

    result = announcements_collection.insert_one(announcement)

    announcement["_id"] = str(result.inserted_id)
    return announcement


@router.put("/admin/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    title: str,
    message: str,
    end_date: str,
    start_date: Optional[str] = None,
    priority: Optional[str] = "medium",
    username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Update an announcement.
    Requires authentication as a teacher/admin.
    """
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    # Validate dates
    if end_date:
        try:
            datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400, detail="end_date must be in YYYY-MM-DD format")

    if start_date:
        try:
            datetime.strptime(start_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400, detail="start_date must be in YYYY-MM-DD format")

    try:
        obj_id = ObjectId(announcement_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")

    update_data = {
        "title": title,
        "message": message,
        "start_date": start_date,
        "end_date": end_date,
        "priority": priority,
        "updated_by": username,
        "updated_at": datetime.now().isoformat()
    }

    result = announcements_collection.update_one(
        {"_id": obj_id},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    # Return updated announcement
    announcement = announcements_collection.find_one({"_id": obj_id})
    announcement["_id"] = str(announcement["_id"])
    return announcement


@router.delete("/admin/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    username: Optional[str] = Query(None)
) -> Dict[str, str]:
    """
    Delete an announcement.
    Requires authentication as a teacher/admin.
    """
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required for this action")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    try:
        obj_id = ObjectId(announcement_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")

    result = announcements_collection.delete_one({"_id": obj_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted successfully"}
