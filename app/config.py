import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3") # 輸出1024維，和資料表vector(1024)一致
LLM_MODEL = os.getenv("LLM_MODEL", "gemma4:26b")
REPORT_DIR = os.getenv("REPORT_DIR", "data/annual_reports") # 年報PDF放置資料夾