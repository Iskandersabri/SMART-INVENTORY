from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.database import Base, engine, get_db

from app.schemas import (
    ProductCreate,
    CategoryCreate,
    InventoryCreate,
    ClientCreate,
    SellerCreate,
    LoginRequest,
    ClientRespond,
    SellerRespond,
    RefreshRequest,
    TokenResponse,
)
from app.services import addProductServ, addCategoryServ, addInventoryServ
from app.services import deleteProductServ, deleteCategoryServ, deleteInventoryServ
from app.services import updateProductServ
from app.services import (
    ClientRegister,
    SellerRegister,
    login,
    getCurrentUser,
    requireInventoryManager,
    refreshToken,
    logout,
)
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail startup clearly if PostgreSQL is unavailable; Compose waits for health.
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    Base.metadata.create_all(bind=engine)
    yield



app = FastAPI(title="Smart Inventory API", lifespan=lifespan)

@app.get("/", dependencies=[Depends(getCurrentUser)])
def root():
    return {"status": "ok", "message": "HEY AMIGO   "}

@app.post('/Product', dependencies=[Depends(requireInventoryManager)])
def addProductRoot(product: ProductCreate, database : Session = Depends(get_db)):
    return addProductServ(productIn= product, databaseIn= database)

@app.post('/Category', dependencies=[Depends(requireInventoryManager)])
def addCategoryRoot(category: CategoryCreate, database : Session = Depends(get_db)):
    return addCategoryServ(categoryIn= category, databaseIn= database)

@app.post('/inventory', dependencies=[Depends(requireInventoryManager)])
def addInventoryRoot(inventory: InventoryCreate, database: Session = Depends(get_db)):
    return addInventoryServ(inventoryIn= inventory, databaseIn= database)

@app.delete('/Product/{product}', dependencies=[Depends(requireInventoryManager)])
def deleteProductRoot(product: int, database: Session = Depends(get_db)):
    return deleteProductServ(idIn= product, databaseIn=database)

@app.delete('/Category/{category}', dependencies=[Depends(requireInventoryManager)])
def deleteCategoryRoot(category: int, database: Session = Depends(get_db)):
    return deleteCategoryServ(idIn= category, databaseIn=database)

@app.delete('/Inventory/{inventory}', dependencies=[Depends(requireInventoryManager)])
def deleteInventoryRoot(inventory: int, database: Session = Depends(get_db)):
    return deleteInventoryServ(idIn= inventory, databaseIn=database)

@app.put('/Product/{productId}', dependencies=[Depends(requireInventoryManager)])
def updateProductRoot(
    productId: int,
    product: ProductCreate,
    database: Session = Depends(get_db),
):
    product.id = productId
    return updateProductServ(new= product, databaseIn= database)

@app.post('/auth/client/register', response_model=ClientRespond)
def registerClient(client: ClientCreate, database: Session = Depends(get_db)):
    return ClientRegister(client=client, databaseIn=database)

@app.post('/auth/seller/register', response_model=SellerRespond)
def registerSeller(seller: SellerCreate, database: Session = Depends(get_db)):
    return SellerRegister(seller=seller, databaseIn=database)

@app.post('/auth/login')
def loginUser(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    database: Session = Depends(get_db),
):
    if '@' in form.username:
        request = LoginRequest(email=form.username, password=form.password)
    else:
        request = LoginRequest(phone=form.username, password=form.password)
    return login(request=request, databaseIn=database)

@app.post('/auth/refresh', response_model=TokenResponse)
def refreshUserToken(request: RefreshRequest, database: Session = Depends(get_db)):
    return refreshToken(request=request, database=database)

@app.post('/auth/logout')
def logoutUser(request: RefreshRequest, database: Session = Depends(get_db)):
    logout(request=request, database=database)
    return {'message': 'Logged out'}

@app.get('/auth/me')
def currentUser(current_user=Depends(getCurrentUser)):
    return {
        'id': current_user.id,
        'first_name': current_user.first_name,
        'last_name': current_user.last_name,
        'email': current_user.email,
        'phone': current_user.phone,
        'role': current_user.type,
    }


