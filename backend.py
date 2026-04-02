"""
FastAPI backend for MedAI chatbot with Gemini API integration.
"""
import os
from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from pydantic import BaseModel

# Load environment variables
load_dotenv()

# Pydantic models
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

class SymptomCheckRequest(BaseModel):
    symptoms: str
    age: Optional[int] = None
    duration: Optional[str] = None
    language: str = "uz"

class GeminiService:
    """Service layer for Gemini API interactions."""

    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        self.client = genai.Client(api_key=self.api_key)
        self.model = "gemini-2.5-flash-lite"

    def generate_response(self, prompt: str) -> str:
        """Generate a response from Gemini model."""
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            if not response or not response.text:
                raise ValueError("Empty response from Gemini API")
            return response.text
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")

    def generate_symptom_analysis(self, symptoms: str, age: Optional[int], duration: Optional[str], language: str = "uz") -> str:
        """Generate a medical analysis prompt based on user symptoms and data."""
        # Build context sections dynamically
        age_context = f"Patient age: {age} years old." if age else "Patient age: Not specified."
        duration_context = f"Symptom duration: {duration}." if duration else "Symptom duration: Not specified."
        
        # Language-specific instructions
        instructions = {
            "uz": {
                "role": "Siz professional tibbiy maslahatchisiz. Foydalanuvchining simptomlarini tahlil qiling.",
                "task": "Quyidagi ma'lumotlarga asoslanib, dastlabki tibbiy tahlil bering.",
                "format": """Iltimos, quyidagi formatda javob bering:
1. Ehtimoliy holatlar (3-5 ta)
2. Tavsiyalar (nima qilish kerak)
3. Qachon shifokorga murojaat qilish kerak (ogohlantirish belgilari)
4. Umumiy maslahat""",
                "disclaimer": "DIQQAT: Bu faqat dastlabki umumiy tahlil. Aniq tashxis uchun shifokorga murojaat qiling."
            },
            "ru": {
                "role": "Вы профессиональный медицинский консультант. Проанализируйте симптомы пользователя.",
                "task": "На основе следующей информации дайте предварительный медицинский анализ.",
                "format": """Пожалуйста, ответьте в следующем формате:
1. Возможные состояния (3-5)
2. Рекомендации (что делать)
3. Когда обращаться к врачу (предупреждающие знаки)
4. Общий совет""",
                "disclaimer": "ВНИМАНИЕ: Это только предварительный анализ. Для точного диагноза обратитесь к врачу."
            },
            "en": {
                "role": "You are a professional medical consultant. Analyze the user's symptoms.",
                "task": "Based on the following information, provide a preliminary medical analysis.",
                "format": """Please respond in the following format:
1. Possible conditions (3-5)
2. Recommendations (what to do)
3. When to see a doctor (warning signs)
4. General advice""",
                "disclaimer": "WARNING: This is only a preliminary analysis. For an accurate diagnosis, please consult a doctor."
            }
        }
        
        lang = instructions.get(language, instructions["uz"])
        
        # Build the complete prompt
        prompt = f"""{lang["role"]}

{lang["task"]}

PATIENT INFORMATION:
- Symptoms: {symptoms}
- {age_context}
- {duration_context}

{lang["format"]}

{lang["disclaimer"]}"""
        
        return self.generate_response(prompt)

# Global service instance
gemini_service: Optional[GeminiService] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources."""
    global gemini_service
    gemini_service = GeminiService()
    yield
    gemini_service = None

app = FastAPI(
    title="MedAI Chatbot API",
    description="FastAPI backend for Gemini-powered medical chatbot",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "MedAI Chatbot API is running"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat endpoint that processes user messages and returns Gemini responses.
    """
    if not gemini_service:
        raise HTTPException(status_code=500, detail="Service not initialized")

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    try:
        response_text = gemini_service.generate_response(request.message)
        return ChatResponse(response=response_text)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/chat-with-image", response_model=ChatResponse)
async def chat_with_image(
    message: str = Form(...),
    image: UploadFile = File(None)
):
    """
    Chat endpoint that supports both text and optional image input.
    """
    if not gemini_service:
        raise HTTPException(status_code=500, detail="Service not initialized")

    if not message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    try:
        # For now, process text only (image processing can be added later)
        response_text = gemini_service.generate_response(message)
        return ChatResponse(response=response_text)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/check-symptoms", response_model=ChatResponse)
async def check_symptoms(request: SymptomCheckRequest):
    """
    Symptom checking endpoint that analyzes user symptoms with age and duration.
    Builds a dynamic prompt and returns Gemini's analysis.
    """
    if not gemini_service:
        raise HTTPException(status_code=500, detail="Service not initialized")

    if not request.symptoms.strip():
        raise HTTPException(status_code=400, detail="Symptoms cannot be empty")

    try:
        response_text = gemini_service.generate_symptom_analysis(
            symptoms=request.symptoms,
            age=request.age,
            duration=request.duration,
            language=request.language
        )
        return ChatResponse(response=response_text)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
