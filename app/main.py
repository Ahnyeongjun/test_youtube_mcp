import sys
import subprocess
from contextlib import asynccontextmanager
from fastapi import FastAPI
from dotenv import load_dotenv

load_dotenv()

from app.api.api import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # FastAPI 시작 시 MCP 서버(SSE :8071) 자동 기동
    process = subprocess.Popen(
        [sys.executable, "-m", "app.search.server", "sse"]
    )
    yield
    process.terminate()
    process.wait()


app = FastAPI(title="YouTube 반대관점 MCP Client", lifespan=lifespan)
app.include_router(router=router)


if __name__ == "__main__":
    import uvicorn
    # reload=False: lifespan subprocess 관리와 충돌 방지
    uvicorn.run("app.main:app", host="0.0.0.0", port=8082, reload=False)
