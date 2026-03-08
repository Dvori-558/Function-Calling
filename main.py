from fastapi import FastAPI
from pydantic import BaseModel
from agent_service import agent
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("index.html", encoding='utf-8') as f:
        return f.read()
class Message(BaseModel):
    message: str

@app.post("/agent")
async def read_message(msg: Message):
    response = await agent(msg.message)
    return {"response": response}
