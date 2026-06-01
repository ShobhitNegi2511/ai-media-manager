
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
  
    SECRET_KEY  = os.getenv("SECRET_KEY", "dev-secret-change-me")
    PORT        = int(os.getenv("FLASK_PORT", 5000))
    DEBUG       = os.getenv("FLASK_ENV", "production") == "development"

    GEMINI_API_KEY      = os.getenv("GEMINI_API_KEY", "")          
    OPENAI_API_KEY      = os.getenv("OPENAI_API_KEY", "")         
    REDDIT_CLIENT_ID    = os.getenv("REDDIT_CLIENT_ID", "")
    REDDIT_CLIENT_SECRET= os.getenv("REDDIT_CLIENT_SECRET", "")
    REDDIT_USER_AGENT   = os.getenv("REDDIT_USER_AGENT", "AiMediaManager/1.0")
    NEWS_API_KEY        = os.getenv("NEWS_API_KEY", "")
    YOUTUBE_API_KEY     = os.getenv("YOUTUBE_API_KEY", "")

   
    CACHE_DIR         = os.path.join(os.path.dirname(__file__), "cache")
    CACHE_TTL_TRENDS  = int(os.getenv("CACHE_TTL_TRENDS",  1800))
    CACHE_TTL_IDEAS   = int(os.getenv("CACHE_TTL_IDEAS",   3600))


    DB_PATH = os.path.join(os.path.dirname(__file__), "data", "history.json")


    VIDEO_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "video_output")
    VIDEO_FRAME_SIZE = (720, 1280)   # 9:16 portrait — short-form native

  
    LOG_DIR   = os.path.join(os.path.dirname(__file__), "logs")
    LOG_LEVEL = "INFO"

config = Config()
