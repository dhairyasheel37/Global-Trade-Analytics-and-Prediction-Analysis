"""
Grounded AI Trade Copilot API Router.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import CopilotMessageRequest, CopilotMessageResponse
from app.services.copilot_service import answer_trade_question
from app.utils.logger import logger

router = APIRouter(prefix="/copilot", tags=["Grounded AI Trade Copilot"])


@router.post("/ask", response_model=CopilotMessageResponse)
def ask_trade_copilot(
    payload: CopilotMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Executes natural-language analytical routing over verified Pipeline A, Pipeline B,
    4-Model Forecasting Arena, Armington Policy Simulator, and Risk services.
    """
    logger.info(f"User '{current_user.username}' queried AI Copilot: '{payload.question[:80]}'")
    return answer_trade_question(db, payload.question, history=payload.history)
