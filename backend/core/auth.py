"""
Authentication and Rate Limiting for ProHunt AI Brain
Production-grade security with JWT tokens and Redis-based rate limiting
"""

from typing import Optional, Dict, List
from datetime import datetime, timedelta
import secrets
import hashlib
from fastapi import HTTPException, Security, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
import redis.asyncio as redis
from sqlalchemy import Column, String, Boolean, DateTime, JSON, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.asyncio import AsyncSession
import time

Base = declarative_base()

# Security settings
SECRET_KEY = secrets.token_urlsafe(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer
security = HTTPBearer()

class User(Base):
    """
    User model for authentication
    """
    __tablename__ = 'users'

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    username = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    api_key = Column(String, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    permissions = Column(JSON)
    rate_limit_tier = Column(String, default="standard")
    usage_stats = Column(JSON)

class ApiKey(Base):
    """
    API Key model for service authentication
    """
    __tablename__ = 'api_keys'

    id = Column(String, primary_key=True)
    key = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    user_id = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime)
    is_active = Column(Boolean, default=True)
    permissions = Column(JSON)
    rate_limit = Column(Integer, default=100)  # Requests per minute
    usage_count = Column(Integer, default=0)

class TokenData(BaseModel):
    """
    Token payload structure
    """
    username: Optional[str] = None
    user_id: Optional[str] = None
    permissions: List[str] = []
    exp: Optional[datetime] = None

class AuthManager:
    """
    Handles authentication and authorization
    """

    def __init__(self, redis_client: redis.Redis, db_session):
        self.redis = redis_client
        self.db_session = db_session

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify password against hash
        """
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """
        Hash password
        """
        return pwd_context.hash(password)

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None):
        """
        Create JWT access token
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    def create_refresh_token(self, data: dict):
        """
        Create JWT refresh token
        """
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode = data.copy()
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    async def verify_token(self, credentials: HTTPAuthorizationCredentials = Security(security)):
        """
        Verify JWT token
        """
        token = credentials.credentials

        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            username: str = payload.get("sub")
            if username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication credentials",
                    headers={"WWW-Authenticate": "Bearer"},
                )

            # Check if token is blacklisted
            is_blacklisted = await self.redis.get(f"blacklist:token:{token}")
            if is_blacklisted:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has been revoked"
                )

            return TokenData(
                username=username,
                user_id=payload.get("user_id"),
                permissions=payload.get("permissions", [])
            )

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )

    async def verify_api_key(self, api_key: str) -> Optional[ApiKey]:
        """
        Verify API key
        """
        async with self.db_session() as session:
            # Hash the API key for lookup
            key_hash = hashlib.sha256(api_key.encode()).hexdigest()

            # Check cache first
            cached = await self.redis.get(f"apikey:{key_hash}")
            if cached:
                return ApiKey(**json.loads(cached))

            # Query database
            result = await session.execute(
                select(ApiKey).where(ApiKey.key == key_hash, ApiKey.is_active == True)
            )
            api_key_obj = result.scalar_one_or_none()

            if api_key_obj:
                # Cache for 5 minutes
                await self.redis.setex(
                    f"apikey:{key_hash}",
                    300,
                    api_key_obj.json()
                )

                # Update last used
                api_key_obj.last_used = datetime.utcnow()
                api_key_obj.usage_count += 1
                await session.commit()

            return api_key_obj

    def generate_api_key(self) -> str:
        """
        Generate a new API key
        """
        return f"pk_{secrets.token_urlsafe(32)}"

    async def revoke_token(self, token: str):
        """
        Revoke a JWT token by blacklisting it
        """
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            exp = payload.get("exp")
            if exp:
                # Blacklist until expiration
                ttl = exp - datetime.utcnow().timestamp()
                if ttl > 0:
                    await self.redis.setex(f"blacklist:token:{token}", int(ttl), "1")
        except:
            pass

class RateLimiter:
    """
    Redis-based rate limiting
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.tiers = {
            "basic": {"requests": 10, "window": 60},      # 10 req/min
            "standard": {"requests": 100, "window": 60},   # 100 req/min
            "premium": {"requests": 1000, "window": 60},   # 1000 req/min
            "unlimited": {"requests": float('inf'), "window": 60}
        }

    async def check_rate_limit(self, identifier: str, tier: str = "standard") -> Tuple[bool, Dict]:
        """
        Check if request is within rate limit
        """
        config = self.tiers.get(tier, self.tiers["standard"])
        max_requests = config["requests"]
        window = config["window"]

        if max_requests == float('inf'):
            return True, {"allowed": True, "limit": "unlimited"}

        # Use sliding window counter
        now = time.time()
        pipeline = self.redis.pipeline()
        key = f"rate_limit:{identifier}"

        # Remove old entries
        pipeline.zremrangebyscore(key, 0, now - window)

        # Count current requests
        pipeline.zcard(key)

        # Add current request
        pipeline.zadd(key, {str(now): now})

        # Set expiry
        pipeline.expire(key, window)

        results = await pipeline.execute()
        request_count = results[1]

        if request_count < max_requests:
            return True, {
                "allowed": True,
                "requests": request_count + 1,
                "limit": max_requests,
                "remaining": max_requests - request_count - 1,
                "reset": int(now + window)
            }
        else:
            return False, {
                "allowed": False,
                "requests": request_count,
                "limit": max_requests,
                "remaining": 0,
                "reset": int(now + window),
                "retry_after": window
            }

    async def get_usage_stats(self, identifier: str) -> Dict:
        """
        Get current usage statistics
        """
        key = f"rate_limit:{identifier}"
        now = time.time()

        # Count requests in different time windows
        hour_ago = now - 3600
        day_ago = now - 86400

        hour_count = await self.redis.zcount(key, hour_ago, now)
        day_count = await self.redis.zcount(key, day_ago, now)

        return {
            "last_hour": hour_count,
            "last_day": day_count,
            "timestamp": datetime.now().isoformat()
        }

class PermissionChecker:
    """
    Check user permissions for different operations
    """

    def __init__(self):
        self.permissions = {
            "read": ["view_knowledge", "search", "chat"],
            "write": ["add_knowledge", "edit_knowledge", "ingest"],
            "admin": ["manage_users", "view_analytics", "configure_system"],
            "integration": ["sync_notion", "sync_gmail", "webhook"]
        }

    def has_permission(self, user_permissions: List[str], required_permission: str) -> bool:
        """
        Check if user has required permission
        """
        return required_permission in user_permissions or "admin" in user_permissions

    def require_permission(self, permission: str):
        """
        Decorator to require specific permission
        """
        def decorator(func):
            async def wrapper(*args, **kwargs):
                # Get user from request context
                user = kwargs.get("current_user")
                if not user:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication required"
                    )

                if not self.has_permission(user.permissions, permission):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Permission '{permission}' required"
                    )

                return await func(*args, **kwargs)
            return wrapper
        return decorator

# Dependency injection functions for FastAPI
async def get_current_user(auth_manager: AuthManager, credentials: HTTPAuthorizationCredentials = Security(security)):
    """
    Get current user from JWT token
    """
    token_data = await auth_manager.verify_token(credentials)
    return token_data

async def check_rate_limit(rate_limiter: RateLimiter, current_user: TokenData = Depends(get_current_user)):
    """
    Check rate limit for current user
    """
    identifier = current_user.user_id or current_user.username
    allowed, stats = await rate_limiter.check_rate_limit(identifier)

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={
                "X-RateLimit-Limit": str(stats["limit"]),
                "X-RateLimit-Remaining": str(stats["remaining"]),
                "X-RateLimit-Reset": str(stats["reset"]),
                "Retry-After": str(stats["retry_after"])
            }
        )

    return stats