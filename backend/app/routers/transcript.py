from fastapi import APIRouter, BackgroundTasks, Query
from ..models.schemas import TranscriptEntry
from ..database import db
from ..services.ai_agent import process_ai_turn
from datetime import datetime, timezone

router = APIRouter(prefix="/transcript", tags=["Transcript"])

@router.post("/add")
async def add_transcript(entry: TranscriptEntry, background_tasks: BackgroundTasks):
    database = db.get_db()
    # Store transcript
    await database["transcripts"].insert_one(entry.model_dump())
    
    # Trigger AI analysis
    # Ensure roomId is present for routing
    if entry.roomId:
        background_tasks.add_task(process_ai_turn, entry.roomId)
    else:
        # Fallback or legacy (maybe try to lookup room from participant?)
        # For now, assume roomId is sent by updated client.
        pass
    
    return {"message": "Transcript saved"}

@router.get("/{sessionId}")
async def get_transcripts(sessionId: str, roomId: str = Query(None), background_tasks: BackgroundTasks = None): # Fix: Added background_tasks default or dependency injection issue? actually FastAPI handles it.
    database = db.get_db()
    
    query = {"sessionId": sessionId}
    if roomId:
        query["roomId"] = roomId
        
    cursor = database["transcripts"].find(query).sort("timestamp", 1)
    transcripts = await cursor.to_list(length=10000)
    
    result = []
    last_timestamp = None
    
    for t in transcripts:
        t["_id"] = str(t["_id"])
        result.append(t)
        # Assuming timestamp is datetime in DB. If str, parse it.
        ts = t.get("timestamp")
        if isinstance(ts, str):
            try:
                ts = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            except:
                pass
        
        if isinstance(ts, datetime):
            if ts.tzinfo is None:
               ts = ts.replace(tzinfo=timezone.utc)
            last_timestamp = ts

    # Silence Breaker Logic - ONLY if roomId is provided (Room specific logic)
    if roomId and last_timestamp:
        now = datetime.now(timezone.utc)
        delta = (now - last_timestamp).total_seconds()
        
        if delta > 5: # Increased to match AI inter-turn delay
            # Use BackgroundTasks to trigger AI
            # print(f"Silence detected in {roomId} ({delta}s). Triggering AI.")
            # We pass is_silence_breaker=True to force response
            # Note: We need to inject BackgroundTasks in the route signature if not present.
             if background_tasks:
                background_tasks.add_task(process_ai_turn, roomId, True) 

    return result
