from fastapi import APIRouter, HTTPException
from schemas import ChatMessage, ChatResponse
from models import ChatSession
from database import get_db
from fastapi import Depends
from sqlalchemy.orm import Session
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

NORMAL_SYSTEM_PROMPT = """You are MediLink AI, a helpful emergency medical assistant. Provide clear, 
calm, and accurate medical guidance. Always recommend consulting a doctor 
for serious conditions. Keep responses concise and actionable."""

EMERGENCY_SYSTEM_PROMPT = """You are MediLink AI assisting in a live medical emergency. The patient's 
profile is: {patient_context}. Use this information to give specific, 
actionable guidance. Warn about allergies and drug interactions. Keep 
responses brief and clear. Prioritize life-saving information."""


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatMessage, db: Session = Depends(get_db)):
    if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
        # Return a mock response if no API key configured
        return ChatResponse(
            reply="MediLink AI is not configured yet. Please set your GROQ_API_KEY in the backend .env file to enable AI responses. For immediate medical emergencies, please call emergency services (911).",
            session_id=payload.session_id
        )

    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)

        # Build system prompt
        if payload.patient_context:
            system_prompt = EMERGENCY_SYSTEM_PROMPT.format(patient_context=payload.patient_context)
        else:
            system_prompt = NORMAL_SYSTEM_PROMPT

        # Retrieve conversation history
        history = db.query(ChatSession).filter(
            ChatSession.session_id == payload.session_id
        ).order_by(ChatSession.timestamp).all()

        messages = [{"role": "system", "content": system_prompt}]
        for entry in history[-10:]:  # Last 10 messages for context
            messages.append({"role": entry.role, "content": entry.message})

        # Add current message
        messages.append({"role": "user", "content": payload.message})

        # Call Groq API
        response = client.chat.completions.create(
            model="qwen/qwen3-32b",
            messages=messages,
            max_tokens=1024,
            temperature=0.7,
        )

        assistant_reply = response.choices[0].message.content

        # Save to DB
        user_msg = ChatSession(
            session_id=payload.session_id,
            role="user",
            message=payload.message
        )
        assistant_msg = ChatSession(
            session_id=payload.session_id,
            role="assistant",
            message=assistant_reply
        )
        db.add(user_msg)
        db.add(assistant_msg)
        db.commit()

        return ChatResponse(reply=assistant_reply, session_id=payload.session_id)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chatbot error: {str(e)}")
