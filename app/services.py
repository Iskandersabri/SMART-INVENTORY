from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta, timezone
from typing import Annotated
import os

from app.repositories import addProduct, addCategory, addInventory
from app.repositories import  getProductId, getCategoryId, getInventoryId, getInventoryProductId
from app.repositories import deleteProduct, deleteInventory, deleteCategory
from app.repositories import updateProduct
from app.repositories import addClient, addSeller
from app.repositories import getUserEmail, getUserPhone, getUserId
from app.schemas import ProductCreate, CategoryCreate, InventoryCreate, ClientCreate, SellerCreate, LoginRequest, Payload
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

        return {
            'access_token': createAccessToken(user.id, user.type),
            'token_type': 'bearer'
        }

    if getattr(request, 'phone', None):
        user = getUserPhone(request.phone, databaseIn)
        if not (user and hasher.verify(request.password, user.password)):
            raise HTTPException(status_code=401, detail='Phone or password incorrect')

        return {
            'access_token': createAccessToken(user.id, user.type),
            'token_type': 'bearer'
        }

    raise HTTPException(status_code=401, detail='Email or password incorrect')

def createAccessToken(user_id: int, role: str):
    if not SECRET_KEY:
        raise HTTPException(status_code=500, detail='Authentication secret is not configured')
    try:
        expire_minutes = int(ACCESS_TOKEN_EXPIRE_MINUTES)
    except (TypeError, ValueError):
        raise HTTPException(status_code=500, detail='Invalid authentication expiration configuration')

    payload = Payload(
        sub=str(user_id),
        role=role,
        exp=datetime.now(timezone.utc) + timedelta(minutes=expire_minutes),
    )
    return jwt.encode(payload.model_dump(), SECRET_KEY, algorithm=ALGORITHM or 'HS256')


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
