from motor.motor_asyncio import AsyncIOMotorClient
from .config import settings
import logging

logger = logging.getLogger(__name__)

class Database:
    client: AsyncIOMotorClient = None

    def connect(self):
        if not settings.MONGO_URI:
            logger.warning("MONGO_URI not set. Database connection will fail.")
            return
        
        self.client = AsyncIOMotorClient(settings.MONGO_URI)
        logger.info("Connected to MongoDB via Motor")

    def get_db(self):
        return self.client.get_database("virtual_gd_app") # Default DB name

    def close(self):
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")

db = Database()

async def get_database():
    return db.get_db()
