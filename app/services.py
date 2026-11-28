from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta, timezone
from typing import Annotated
import hashlib
import os
import secrets
from uuid import uuid4

from app.repositories import addProduct, addCategory, addInventory
from app.repositories import  getProductId, getCategoryId, getInventoryId, getInventoryProductId
from app.repositories import deleteProduct, deleteInventory, deleteCategory
from app.repositories import updateProduct
from app.repositories import addClient, addSeller
from app.repositories import getUserEmail, getUserPhone, getUserId
from app.models import RefreshToken, User
from app.schemas import (
    ProductCreate,
    CategoryCreate,
    InventoryCreate,
    ClientCreate,
    SellerCreate,
    LoginRequest,
    Payload,
    RefreshRequest,
    TokenResponse,
)
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from app.database import get_db

load_dotenv()

from pwdlib import PasswordHash
hasher = PasswordHash.recommended()

import jwt
SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITHM = os.getenv('ALGORITHM')
ACCESS_TOKEN_EXPIRE_MINUTES = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
REFRESH_TOKEN_EXPIRE_DAYS = os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def addProductServ(productIn : ProductCreate, databaseIn):
    return addProduct(product= productIn, database=databaseIn)

def addCategoryServ(categoryIn: CategoryCreate, databaseIn):
    return addCategory(category=categoryIn, database= databaseIn)

def addInventoryServ(inventoryIn: InventoryCreate, databaseIn):
    return addInventory(inventory=inventoryIn, database= databaseIn)

def getProductServ(idIn: int, databaseIn):
    item = getProductId(id= idIn, database= databaseIn)

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    return item

def getCategoryServ(idIn: int, databaseIn):
    item = getCategoryId(id= idIn, database= databaseIn)

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    return item

def getInventoryServ(idIn: int, databaseIn):
    item = getInventoryId(id= idIn, database= databaseIn)

    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    return item

def deleteProductServ(idIn: int, databaseIn):
    product = getProductServ(idIn=idIn, databaseIn= databaseIn)

    invId = getInventoryProductId(product_id= product.id, database= databaseIn)
    deleteInventoryServ(idIn= invId, databaseIn= databaseIn)
    return deleteProduct(product, databaseIn)

def deleteInventoryServ(idIn: int, databaseIn):
    inventory = getInventoryServ(idIn=idIn, databaseIn= databaseIn)

    return deleteInventory(inventory= inventory, database= databaseIn)

def deleteCategoryServ(idIn: int, databaseIn):
    category = getCategoryServ(idIn=idIn, databaseIn= databaseIn)

    return deleteCategory(category= category, database= databaseIn)


def updateProductServ( new:ProductCreate, databaseIn):
    old = getProductId(id= new.id, database= databaseIn)

    if not old:
            raise HTTPException(status_code=404, detail="Product not found")

    return updateProduct(old= old, new= new, database= databaseIn)






def ClientRegister(client: ClientCreate, databaseIn):

    if (getUserEmail(email= client.email, database= databaseIn)):
        raise HTTPException(status_code=409, detail='Email already used')
    if (getUserPhone(client.phone, database= databaseIn)):
        raise HTTPException(status_code=409, detail='Phone already used')

    client.password = hasher.hash(client.password)
    return addClient(user= client, database= databaseIn)

def SellerRegister(seller: SellerCreate, databaseIn):
    if (getUserEmail(email= seller.email, database= databaseIn)):
        raise HTTPException(status_code=409, detail='Email already used')
    if (getUserPhone(seller.phone, database= databaseIn)):
        raise HTTPException(status_code=409, detail='Phone already used')

    seller.password = hasher.hash(seller.password)
    return addSeller(user= seller, database= databaseIn)

def login(request: LoginRequest, databaseIn):
    if getattr(request, 'email', None):
        user = getUserEmail(request.email, databaseIn)
        if not (user and hasher.verify(request.password, user.password)):
            raise HTTPException(status_code=401, detail='Email or password incorrect')

        return createTokenPair(user, databaseIn)

    if getattr(request, 'phone', None):
        user = getUserPhone(request.phone, databaseIn)
        if not (user and hasher.verify(request.password, user.password)):
            raise HTTPException(status_code=401, detail='Phone or password incorrect')

        return createTokenPair(user, databaseIn)

    raise HTTPException(status_code=401, detail='Email or password incorrect')

def _configured_lifetime(value: str, unit: str) -> timedelta:
    try:
        amount = int(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=500, detail=f'Invalid token lifetime configuration: {unit}')
    if amount <= 0:
        raise HTTPException(status_code=500, detail=f'Token lifetime must be positive: {unit}')
    return timedelta(**{unit: amount})


def _refresh_token_hash(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def createAccessToken(user_id: int, role: str, expires_at: datetime | None = None):
    if not SECRET_KEY:
        raise HTTPException(status_code=500, detail='Authentication secret is not configured')

    now = datetime.now(timezone.utc)
    payload = Payload(
        sub=str(user_id),
        role=role,
        exp=expires_at or now + _configured_lifetime(ACCESS_TOKEN_EXPIRE_MINUTES, 'minutes'),
    )
    return jwt.encode(payload.model_dump(), SECRET_KEY, algorithm=ALGORITHM or 'HS256')


def createTokenPair(
    user: User,
    database: Session,
    family_id: str | None = None,
    refresh_expires_at: datetime | None = None,
) -> TokenResponse:
    now = datetime.now(timezone.utc)
    if refresh_expires_at is None:
        refresh_expires_at = now + _configured_lifetime(REFRESH_TOKEN_EXPIRE_DAYS, 'days')

    access_expires_at = min(
        now + _configured_lifetime(ACCESS_TOKEN_EXPIRE_MINUTES, 'minutes'),
        refresh_expires_at,
    )
    raw_refresh_token = secrets.token_urlsafe(48)
    database.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or str(uuid4()),
            token_hash=_refresh_token_hash(raw_refresh_token),
            expires_at=refresh_expires_at,
        )
    )
    access_token = createAccessToken(user.id, user.type, expires_at=access_expires_at)
    database.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh_token,
        expires_in=max(1, int((access_expires_at - now).total_seconds())),
    )


def refreshToken(request: RefreshRequest, database: Session) -> TokenResponse:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Invalid or expired refresh token',
    )
    token_record = (
        database.query(RefreshToken)
        .filter(RefreshToken.token_hash == _refresh_token_hash(request.refresh_token))
        .with_for_update()
        .first()
    )
    if token_record is None:
        raise credentials_error

    now = datetime.now(timezone.utc)
    token_expiry = token_record.expires_at
    if token_expiry.tzinfo is None:
        token_expiry = token_expiry.replace(tzinfo=timezone.utc)

    if token_record.revoked_at is not None:
        revokeTokenFamily(token_record.family_id, database, now)
        database.commit()
        raise credentials_error

    if token_expiry <= now:
        token_record.revoked_at = now
        database.commit()
        raise credentials_error

    user = getUserId(user_id=token_record.user_id, database=database)
    if user is None:
        revokeTokenFamily(token_record.family_id, database, now)
        database.commit()
        raise credentials_error

    family_id = token_record.family_id
    token_record.revoked_at = now
    return createTokenPair(
        user,
        database,
        family_id=family_id,
        refresh_expires_at=now + _configured_lifetime(REFRESH_TOKEN_EXPIRE_DAYS, 'days'),
    )


def revokeTokenFamily(family_id: str, database: Session, revoked_at: datetime | None = None) -> None:
    database.query(RefreshToken).filter(
        RefreshToken.family_id == family_id,
        RefreshToken.revoked_at.is_(None),
    ).update(
        {RefreshToken.revoked_at: revoked_at or datetime.now(timezone.utc)},
        synchronize_session=False,
    )


def logout(request: RefreshRequest, database: Session) -> None:
    token_record = (
        database.query(RefreshToken)
        .filter(RefreshToken.token_hash == _refresh_token_hash(request.refresh_token))
        .with_for_update()
        .first()
    )
    if token_record is not None:
        revokeTokenFamily(token_record.family_id, database)
    database.commit()


def getCurrentUser(
    token: Annotated[str, Depends(oauth2_scheme)],
    databaseIn: Session = Depends(get_db),
):
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Could not validate credentials',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    if not SECRET_KEY:
        raise HTTPException(status_code=500, detail='Authentication secret is not configured')

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM or 'HS256'])
        user_id = int(payload['sub'])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise credentials_error

    user = getUserId(user_id=user_id, database=databaseIn)
    if user is None:
        raise credentials_error
    return user


def requireInventoryManager(current_user: User = Depends(getCurrentUser)) -> User:
    if current_user.type not in {'seller', 'admin'}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Seller or admin access required')
    return current_user
