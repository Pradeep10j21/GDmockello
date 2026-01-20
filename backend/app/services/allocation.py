from ..services.script_generator import generate_topic_script
import random
import uuid
import asyncio
from datetime import datetime
from ..constants import GD_TOPICS
from ..database import db
from ..models.schemas import ParticipantRole, ParticipantModel, RoomModel, TranscriptEntry
from .ai_agent import process_ai_turn

async def allocate_rooms(sessionId: str):
    """
    Allocates waiting participants into rooms of 5.
    Injects AI participants if needed.
    Generates a unique script for each room.
    """
    database = db.get_db()
    
    # 1. Fetch all human participants in this session who are NOT yet in a room
    cursor = database["participants"].find({
        "sessionId": sessionId,
        "roomId": None,
        "role": ParticipantRole.HUMAN
    })
    
    waiting_humans = await cursor.to_list(length=1000)
    
    if not waiting_humans:
        return {"message": "No waiting participants to allocate"}

    groups = []
    # Chunk into groups of up to 5
    for i in range(0, len(waiting_humans), 5):
        groups.append(waiting_humans[i:i+5])

    allocated_rooms = []

    for group in groups:
        human_count = len(group)
        ai_needed = 5 - human_count
        
        room_id = str(uuid.uuid4())
        room_participants = []
        
        # Add Humans
        for human in group:
            room_participants.append(human["peerId"])
            # Update human with roomId
            await database["participants"].update_one(
                {"_id": human["_id"]},
                {"$set": {"roomId": room_id}}
            )

        # Add AI
        for _ in range(ai_needed):
            ai_peer_id = f"ai-{uuid.uuid4()}"
            ai_participant = ParticipantModel(
                participantId=str(uuid.uuid4()),
                sessionId=sessionId,
                peerId=ai_peer_id,
                role=ParticipantRole.AI,
                name=f"AI Student", 
                roomId=room_id
            )
            # Insert AI into participants collection
            await database["participants"].insert_one(ai_participant.model_dump())
            room_participants.append(ai_peer_id)
            
        # Select Random Topic & Generate Script
        topic = random.choice(GD_TOPICS)
        print(f"Generating script for Room {room_id} on topic: {topic}")
        script = await generate_topic_script(topic)

        # Create Room
        room = RoomModel(
            roomId=room_id,
            sessionId=sessionId,
            participants=room_participants,
            aiCount=ai_needed,
            topic=topic,
            script=script,
            current_script_index=0
        )
        
        await database["rooms"].insert_one(room.model_dump())
        allocated_rooms.append(room)
        
        # Trigger Initial Greeting from First AI (if any AI exists)
        if ai_needed > 0:
            first_ai = room_participants[len(group)] # The first AI appended
            
            # Use the first line of the script as the greeting if available, 
            # OR just a generic header + first script line.
            # Let's stick to the generated script flow.
            # But the script generator returns just "text". 
            # Let's have the AI start immediately by "processing" the first turn?
            # Or manually insert the first turn to kick things off.
            
            greeting_text = f"Hello everyone! The topic is {topic}. "
            
            # Insert transcript immediately to show up in chat
            await database["transcripts"].insert_one(TranscriptEntry(
                sessionId=sessionId,
                roomId=room_id,
                speakerId=first_ai,
                text=greeting_text,
                timestamp=datetime.utcnow()
            ).model_dump())
            
            # Also trigger the *first* script line after a short delay?
            # actually process_ai_turn matches the script reading logic.
            # So if we trigger it, it will read script[0].
            # Let's trigger it.
            asyncio.create_task(process_ai_turn(room_id)) 

            print(f"Allocated Room {room_id} with {human_count} humans. Topic: {topic}. Script len: {len(script)}")

    return {"message": "Allocation complete", "rooms_created": len(allocated_rooms)}
