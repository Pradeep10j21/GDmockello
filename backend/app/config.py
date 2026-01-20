from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    MONGO_URI: str
    AI_API_KEYS: Optional[str] = None # Comma separated list
    
    # PeerJS Configuration (Client-side usage mainly, but good to have envs if we host own server)
    PEERJS_HOST: str = "0.peerjs.com"
    PEERJS_PORT: int = 443
    PEERJS_PATH: str = "/"
    PEERJS_SECURE: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
