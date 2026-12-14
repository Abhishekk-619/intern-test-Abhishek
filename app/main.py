"""
FastAPI application for the AI Course Assistant.
"""
from __future__ import annotations
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, field_validator
from .assistant import CourseAssistant
from .deadline import access_status

app = FastAPI(
    title="Kintric AI Course Assistant",
    description="Answers learner questions using only the course guide.",
    version="1.0.0",
)

_assistant = CourseAssistant()


class QuestionRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("question must not be empty")
        if len(v) > 1000:
            raise ValueError("question must be 1000 characters or fewer")
        return v


class AssistantResponse(BaseModel):
    question: str
    answer: str
    sections: list
    supported: bool
    source: str


class ExtensionRequest(BaseModel):
    enrolment_date: date
    extension_used: bool = False
    today: Optional[date] = None  # for testing; defaults to the server date


class ExtensionResponse(BaseModel):
    access_ends: date
    days_left: int
    can_request_extension: bool
    message: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask", response_model=AssistantResponse)
def ask(body: QuestionRequest) -> AssistantResponse:
    result = _assistant.answer(body.question)
    return AssistantResponse(**result)


@app.post("/extension", response_model=ExtensionResponse)
def check_extension(body: ExtensionRequest) -> ExtensionResponse:
    try:
        status = access_status(body.enrolment_date, body.today, body.extension_used)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return ExtensionResponse(**status.__dict__)


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Kintric Course Assistant</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#f0f4f8;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:1rem}
.chat-container{background:#fff;border-radius:12px;box-shadow:0 4px 24px rgba(0,0,0,.1);width:100%;max-width:680px;display:flex;flex-direction:column;height:85vh}
.chat-header{padding:1.25rem 1.5rem;border-bottom:1px solid #e2e8f0;background:#2563eb;border-radius:12px 12px 0 0;color:#fff}
.chat-header h1{font-size:1.1rem;font-weight:600}
.chat-header p{font-size:.8rem;opacity:.85;margin-top:.2rem}
.chat-messages{flex:1;overflow-y:auto;padding:1.25rem;display:flex;flex-direction:column;gap:.75rem}
.msg{max-width:88%;padding:.75rem 1rem;border-radius:12px;font-size:.9rem;line-height:1.5;white-space:pre-wrap}
.msg.user{background:#2563eb;color:#fff;align-self:flex-end;border-bottom-right-radius:4px}
.msg.bot{background:#f1f5f9;color:#1e293b;align-self:flex-start;border-bottom-left-radius:4px}
.msg.bot.declined{background:#fef3c7;border-left:3px solid #f59e0b}
.citation{font-size:.75rem;color:#64748b;margin-top:.4rem}
.input-row{display:flex;gap:.5rem;padding:1rem 1.25rem;border-top:1px solid #e2e8f0}
.input-row input{flex:1;padding:.65rem 1rem;border:1px solid #cbd5e1;border-radius:8px;font-size:.9rem;outline:none}
.input-row input:focus{border-color:#2563eb}
.input-row button{padding:.65rem 1.25rem;background:#2563eb;color:#fff;border:none;border-radius:8px;cursor:pointer;font-size:.9rem;font-weight:500}
.input-row button:hover{background:#1d4ed8}
.input-row button:disabled{background:#94a3b8;cursor:not-allowed}
.deadline{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;padding:.6rem 1.25rem;border-bottom:1px solid #e2e8f0;font-size:.8rem;color:#334155;background:#f8fafc}
.deadline input[type=date]{padding:.3rem .5rem;border:1px solid #cbd5e1;border-radius:6px;font-size:.8rem}
.deadline button{padding:.3rem .75rem;background:#fff;color:#2563eb;border:1px solid #2563eb;border-radius:6px;cursor:pointer;font-size:.8rem}
.loader{display:inline-block;width:14px;height:14px;border:2px solid #cbd5e1;border-top-color:#2563eb;border-radius:50%;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
</style>
</head>
<body>
<div class="chat-container">
  <div class="chat-header">
    <h1>&#128218; Course Assistant</h1>
    <p>Data Literacy for Managers &middot; Ask me anything about the course</p>
  </div>
  <div class="deadline">
    <label for="enrolled">When did you enrol?</label>
    <input type="date" id="enrolled"/>
    <label><input type="checkbox" id="extended"/> I already had an extension</label>
    <button onclick="checkDeadline()">Check my access deadline</button>
  </div>
  <div class="chat-messages" id="messages">
    <div class="msg bot">Hi! I can answer questions about the Data Literacy for Managers course. What would you like to know?</div>
  </div>
  <div class="input-row">
    <input type="text" id="q" placeholder="Ask a question\u2026" autocomplete="off"/>
    <button id="send" onclick="sendQuestion()">Send</button>
  </div>
</div>
<script>
const input=document.getElementById('q');
const btn=document.getElementById('send');
const msgs=document.getElementById('messages');
input.addEventListener('keydown',e=>{if(e.key==='Enter')sendQuestion()});
function addMsg(text,cls,citation=''){
  const d=document.createElement('div');
  d.className='msg '+cls;
  d.textContent=text;
  if(citation){const c=document.createElement('div');c.className='citation';c.textContent=citation;d.appendChild(c);}
  msgs.appendChild(d);
  msgs.scrollTop=msgs.scrollHeight;
  return d;
}
async function checkDeadline(){
  const d=document.getElementById('enrolled').value;
  if(!d){addMsg('Please pick your enrolment date first.','bot declined');return;}
  try{
    const r=await fetch('/extension',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enrolment_date:d,extension_used:document.getElementById('extended').checked})});
    const data=await r.json();
    if(!r.ok){addMsg(typeof data.detail==='string'?data.detail:'Could not check that date.','bot declined');return;}
    addMsg(data.message,data.can_request_extension&&data.days_left>14?'bot':'bot declined');
  }catch(e){addMsg('Sorry, something went wrong. Please try again.','bot declined');}
}
async function sendQuestion(){
  const q=input.value.trim();
  if(!q)return;
  input.value='';
  btn.disabled=true;
  addMsg(q,'user');
  const loader=addMsg('','bot');
  loader.innerHTML='<span class="loader"></span>';
  try{
    const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});
    const data=await r.json();
    loader.remove();
    const cls=data.supported?'bot':'bot declined';
    const cite=data.sections.length?'Sources: '+data.sections.join(', '):'';
    addMsg(data.answer,cls,cite);
  }catch(e){
    loader.remove();
    addMsg('Sorry, something went wrong. Please try again.','bot declined');
  }
  btn.disabled=false;
  input.focus();
}
</script>
</body>
</html>"""
    return HTMLResponse(content=html)
