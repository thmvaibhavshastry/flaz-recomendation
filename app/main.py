from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import List
import os
from datetime import datetime

from app.models.database import Base
from app.models.schemas import (
    RecommendationRequest,
    RecommendationResponse,
    RecommendationItem,
    FeedbackRequest,
    FeedbackResponse
)
from app.services.recommendation import RecommendationService

# Database setup
DATABASE_URL = "postgresql://postgres:yourpassword@localhost:5432/ai_recommendation"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="FlatZ Recommendation API", version="1.0.0")


# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def read_root():
    return {"message": "FlatZ Recommendation API", "version": "1.0.0"}


@app.get("/v1/reco/homefeed", response_model=RecommendationResponse)
def get_homefeed(
        user_id: int,
        limit: int = 10,
        offset: int = 0,
        db: Session = Depends(get_db)
):
    """Get personalized recommendations for user's home feed"""
    try:
        reco_service = RecommendationService(db)

        # Generate candidates
        candidates = reco_service.generate_candidates(user_id, limit * 2)

        # Rank candidates
        ranked_items = reco_service.rank_candidates(candidates, user_id)

        # Apply pagination
        paginated_items = ranked_items[offset:offset + limit]

        # Format response
        recommendation_items = []
        for item in paginated_items:
            recommendation_items.append(
                RecommendationItem(
                    item_id=item['id'],
                    title=item['title'],
                    category=item['category'],
                    score=item.get('final_score', item['score']),
                    reason=item['reason']
                )
            )

        return RecommendationResponse(
            user_id=user_id,
            items=recommendation_items,
            timestamp=datetime.now()
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/v1/reco/feedback", response_model=FeedbackResponse)
def submit_feedback(
        feedback: FeedbackRequest,
        background_tasks: BackgroundTasks,
        db: Session = Depends(get_db)
):
