import os
from groq import Groq
from ..config import settings
from ..database import db
from ..models.schemas import TranscriptEntry, ParticipantRole
import logging
from datetime import datetime
import asyncio
import random

logger = logging.getLogger(__name__)

# Initialize Groq client pool
clients = []
if settings.AI_API_KEYS:
    keys = [k.strip() for k in settings.AI_API_KEYS.split(",") if k.strip()]
    print(f"DEBUG: Found {len(keys)} keys in settings.")
    for key in keys:
        try:
            clients.append(Groq(api_key=key))
        except Exception as e:
            logger.error(f"Failed to init Groq client key: {e}")
else:
    print("DEBUG: settings.AI_API_KEYS is Empty/None!")

print(f"Initialized {len(clients)} Groq clients.")

# Renamed to Bot Agent - Logic is now "Script Reading"
# Global lock set to prevent concurrent processing/race conditions
processing_locks = set()

async def process_ai_turn(roomId: str, is_silence_breaker: bool = False):
    """
    Reads the next line from the pre-generated script and assigns it to a suitable bot.
    NO API CALLS.
    """
    if roomId in processing_locks:
        return

    processing_locks.add(roomId)
    
    try:
        database = db.get_db()

        # 1. Get Room Data (Script & Index)
        # Note: We now look up by roomId
        room = await database["rooms"].find_one({"roomId": roomId})
        if not room or "script" not in room or not room["script"]:
            # No script found
            return

        script = room["script"]
        index = room.get("current_script_index", 0)

        if index >= len(script):
            print(f"Script finished for room {roomId}.")
            return

        # Natural pause (Gap) before Bot speaks - Increased for natural pacing
        await asyncio.sleep(5) 

        # Re-check updated index/transcript in case of barge-in during sleep?
        room_after = await database["rooms"].find_one({"roomId": roomId})
        index_after = room_after.get("current_script_index", 0)
        
        # If index changed, someone else (another bot process?) advanced it.
        if index != index_after:
             return

        # 2. Get Next Line
        next_turn = script[index]
        sentiment = next_turn.get("sentiment", "Neutral")
        text = next_turn.get("text", "...")

        # 3. Select a Bot based on Sentiment (optional) or Random
        ai_cursor = database["participants"].find({
            "roomId": roomId,
            "role": ParticipantRole.AI
        })
        ai_participants = await ai_cursor.to_list(length=100)
        
        if not ai_participants:
             print("No AI participants found in room.")
             return
             
        # Pick one randomly
        selected_ai = random.choice(ai_participants)
        
        # 4. Speak (Store Transcript)
        ai_entry = TranscriptEntry(
            sessionId=room["sessionId"], # Keep link to session
            roomId=roomId,
            speakerId=selected_ai["peerId"], 
            text=text,
            timestamp=datetime.utcnow(),
        )
        
        await database["transcripts"].insert_one(ai_entry.model_dump())
        logger.info(f"AI Response in {roomId}: {text}")
        print(f"AI Response Generated: {text}")
        
        # 5. Advanced Script Index
        await database["rooms"].update_one(
            {"roomId": roomId},
            {"$inc": {"current_script_index": 1}}
        )

    finally:
        processing_locks.discard(roomId)
