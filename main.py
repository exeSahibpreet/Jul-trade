from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from bot import run_backtest
import uvicorn

app = FastAPI()
templates = Jinja2Templates(directory="templates")

@app.get("/")
async def read_root(request: Request):
    results = run_backtest()
    return templates.TemplateResponse(request=request, name="index.html", context={"results": results})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
