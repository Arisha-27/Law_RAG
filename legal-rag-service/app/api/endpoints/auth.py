"""
Authentication endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasicCredentials, HTTPBasic
from sqlalchemy.orm import Session
from datetime import timedelta, datetime
import logging

from app.db.session import get_db
from app.models.database import User, APIKey
from app.models.schemas import UserCreate, UserResponse, APIKeyCreate, APIKeyResponse
from app.core.security import (
    get_password_hash,
    create_access_token,
    authenticate_user,
    generate_api_key,
    get_current_user
)
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()
basic_auth = HTTPBasic()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    """Register a new user"""
    # Check if user exists
    existing_user = db.query(User).filter(
        (User.email == user.email) | (User.username == user.username)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or username already registered"
        )
    
    # Create new user
    db_user = User(
        email=user.email,
        username=user.username,
        hashed_password=get_password_hash(user.password),
        is_active=True,
        is_superuser=False
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    logger.info(f"New user registered: {db_user.username}")
    
    return db_user


@router.post("/token")
async def login(
    credentials: HTTPBasicCredentials = Depends(basic_auth),
    db: Session = Depends(get_db)
):
    """
    Login and get access token
    
    Use HTTP Basic Auth with username and password
    """
    user = authenticate_user(db, credentials.username, credentials.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=access_token_expires
    )
    
    logger.info(f"User {user.username} logged in")
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


@router.post("/api-keys", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_data: APIKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new API key for the current user"""
    api_key = generate_api_key()
    
    db_key = APIKey(
        user_id=current_user.id,
        key=api_key,
        name=key_data.name,
        is_active=True
    )
    
    db.add(db_key)
    db.commit()
    db.refresh(db_key)
    
    logger.info(f"API key created for user {current_user.username}: {key_data.name}")
    
    return db_key


@router.get("/api-keys")
async def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all API keys for current user"""
    keys = db.query(APIKey).filter(APIKey.user_id == current_user.id).all()
    
    return {
        "api_keys": [
            {
                "id": k.id,
                "name": k.name,
                "key": k.key[:10] + "..." + k.key[-4:],  # Masked
                "is_active": k.is_active,
                "created_at": k.created_at,
                "last_used_at": k.last_used_at,
                "request_count": k.request_count
            }
            for k in keys
        ]
    }


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    key_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an API key"""
    key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.user_id == current_user.id
    ).first()
    
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    db.delete(key)
    db.commit()
    
    logger.info(f"API key {key_id} deleted by user {current_user.username}")


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current user information"""
    return current_user
