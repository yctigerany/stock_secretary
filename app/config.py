import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3") # 輸出1024維，和資料表vector(1024)一致
LLM_MODEL = os.getenv("LLM_MODEL", "gemma4:26b")
REPORT_DIR = os.getenv("REPORT_DIR", "data/annual_reports") # 年報PDF放置資料夾
# LINE Messaging API
LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "ynMtdbl21I/sPMsAdedgthlYileFqVy9A20/hU/CVrivH87qCdyaC+eY5b43vY7Pi33Ba5a4x1f5iRlZFA3EH8d8F9EyDGG8+zgGekicpl1GaiDMV8GA2Gkzdeqi3F6Z7uvdD9Th7evOo/OOzxD0bwdB04t89/1O/w1cDnyilFU=")
LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET", "d6771a50168313754fdcb24c914de68e")
NOTIFY_TOKEN = os.getenv("NOTIFY_TOKEN", "tiger1123")   # 呼叫 /notify/* 用的密碼，自己訂一串亂碼
