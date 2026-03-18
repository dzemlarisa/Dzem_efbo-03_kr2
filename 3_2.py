from fastapi import FastAPI, Query, HTTPException
from typing import Optional

app = FastAPI()

sample_product_1 = {
    "product_id": 123,
    "name": "Smartphone",
    "category": "Electronics",
    "price": 599.99
}

sample_product_2 = {
    "product_id": 456,
    "name": "Phone Case",
    "category": "Accessories",
    "price": 19.99
}

sample_product_3 = {
    "product_id": 789,
    "name": "Iphone",
    "category": "Electronics",
    "price": 1299.99
}

sample_product_4 = {
    "product_id": 101,
    "name": "Headphones",
    "category": "Accessories",
    "price": 99.99
}

sample_product_5 = {
    "product_id": 202,
    "name": "Smartwatch",
    "category": "Electronics",
    "price": 299.99
}

sample_products = [sample_product_1, sample_product_2, sample_product_3, sample_product_4, sample_product_5]
products_dict = {product["product_id"]: product for product in sample_products}

@app.get("/product/{product_id}")
async def get_product(product_id: int):
    """
    Возвращает информацию о продукте по его ID
    """
    if product_id not in products_dict:
        raise HTTPException(status_code=404, detail="Product not found")

    return products_dict[product_id]

@app.get("/products/search")
async def search_products(
        keyword: str = Query(..., description="Ключевое слово для поиска"),
        category: Optional[str] = Query(None, description="Категория для фильтрации"),
):
    """
    Поиск товаров по ключевому слову
    """
    results = []

    keyword_lower = keyword.lower()

    for product in sample_products:
        name_match = keyword_lower in product["name"].lower()

        if name_match:
            if category:
                if product["category"].lower() == category.lower():
                    results.append(product)
            else:
                results.append(product)

    return results