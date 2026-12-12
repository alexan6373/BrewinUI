from fastapi import FastAPI, Request
from fastapi import HTTPException

from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel
from interpreterv4 import Interpreter

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request = request,
        name = "index.html"
    )

class ProgramSubmission(BaseModel):
    source: str

@app.post("/api/receive")
def receive_program(submission: ProgramSubmission):
    interpreter = Interpreter(console_output=False)
    try:
        interpreter.run(submission.source)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    
    return {"output": interpreter.get_output()}