
from app.schemas import ProductCreate, CategoryCreate, InventoryCreate
from app.schemas import ClientCreate, SellerCreate
from app.models import Product, Category, Inventory
from app.models import Client, Seller, User



#========================= ADDERS ==================================

#----------------------------- products ---------------------------

def addProduct(product: ProductCreate, database):
    new = Product(name= product.name, sku= product.sku, price= product.price, description= product.description, category_id= product.category_id)
    database.add(new)
    database.commit()
    database.refresh(new)

    return new

def addCategory(category : CategoryCreate, database):
    new = Category(name = category.name)
    database.add(new)
    database.commit()
    database.refresh(new)

    return new

def addInventory(inventory : InventoryCreate, database):
    new = Inventory(product_id= inventory.product_id, quantity= inventory.quantity, min_stock= inventory.min_stock, max_stock= inventory.max_stock)
    database.add(new)
    database.commit()
    database.refresh(new)

    return new

#----------------------------- users ---------------------------

def addClient(user : ClientCreate, database):
    new = Client(first_name= user.first_name, last_name= user.last_name, email= user.email, phone = user.phone, password = user.password, shipping_address= user.shipping_address)

    database.add(new)
    database.commit()
    database.refresh(new)

    return new

def addSeller(user : SellerCreate, database):
    new = Seller(first_name= user.first_name, last_name= user.last_name, email= user.email, phone = user.phone, password = user.password, store_name = user.store_name, store_logo= user.store_logo)

    database.add(new)
    database.commit()
    database.refresh(new)

    return new







#========================= GETTERS ==================================
def getProductId(id: int, database):
    item = database.query(Product).filter(Product.id == id).first()

    return item

def getCategoryId(id: int, database):
    item = database.query(Category).filter(Category.id == id).first()

    return item

def getInventoryId(id: int, database):
    item = database.query(Inventory).filter(Inventory.id == id).first()

    return item

def getInventoryProductId(product_id: int, database):
    return database.query(Inventory).filter(Inventory.product_id == product_id).first()

def getUserId(user_id: int , database):
    item = database.query(User).filter(User.id == user_id).first()
    if item is None:
        return None

    if item.type == 'seller':
        return database.query(Seller).filter(Seller.id == user_id).first()
    if item.type == 'client':
        return database.query(Client).filter(Client.id == user_id).first()
    return item

def getUserPhone(phone: str, database):
    item = database.query(User).filter(User.phone == phone).first()
    if item is None:
        return None

    if item.type == 'seller':
        return database.query(Seller).filter(Seller.phone == phone).first()
    if item.type == 'client':
        return database.query(Client).filter(Client.phone == phone).first()
    return item

def getUserEmail(email: str, database):
    item = database.query(User).filter(User.email == email).first()
    if item is None:
        return None

    if item.type == 'seller':
        return database.query(Seller).filter(Seller.email == email).first()
    if item.type == 'client':
        return database.query(Client).filter(Client.email == email).first()
    return item




#========================= DELETERS ==================================

def deleteProduct(product: Product, database):
    database.delete(product)
    database.commit()

    return None

def deleteInventory(inventory: Inventory, database):
    database.delete(inventory)
    database.commit()

    return None

def deleteCategory( category : Category, database):
    database.delete(category)
    database.commit()

    return None

def deleteClient( user: Client, database):
    database.delete(user)
    database.commit()

def deleteSeller( user: Seller, database):
    database.delete(user)
    database.commit()


#========================= SETTERS ==================================

def updateProduct( old: Product, new: Product , database):
    old.name = new.name
    old.sku = new.sku
    old.price = new.price
    old.description = new.description
    old.category_id = new.category_id

    database.commit()
    database.refresh(old)

    return old

def updateClient( old: Client, new: Client, database):
    old.first_name = new.first_name
    old.last_name = new.last_name
    old.email = new.email
    old.phone = new.phone
    old.password = new.password
    old.shipping_address = new.shipping_address

    database.commit()
    database.refresh(old)

