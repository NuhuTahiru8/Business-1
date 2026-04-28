from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from flask import Flask, abort, render_template


BASE_DIR = Path(__file__).resolve().parent
PRODUCTS_FILE = BASE_DIR / "products.json"

SELLER_PHONE_E164_NO_PLUS = "233501234567"

app = Flask(__name__)


@dataclass(frozen=True)
class Product:
    id: int
    name: str
    price: str
    image: str
    description: str
    specs: str


def _load_products() -> list[Product]:
    raw = json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("products.json must contain a list")

    products: list[Product] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        products.append(
            Product(
                id=int(item.get("id")),
                name=str(item.get("name", "")).strip(),
                price=str(item.get("price", "")).strip(),
                image=str(item.get("image", "")).strip(),
                description=str(item.get("description", "")).strip(),
                specs=str(item.get("specs", "")).strip(),
            )
        )
    return products


def _get_product_by_id(product_id: int) -> Product | None:
    for product in _load_products():
        if product.id == product_id:
            return product
    return None


def _build_whatsapp_url(product_name: str) -> str:
    message = f"Hello, I want to buy {product_name}"
    encoded_message = quote(message, safe="")
    return f"https://wa.me/{SELLER_PHONE_E164_NO_PLUS}?text={encoded_message}"


@app.get("/")
def home() -> str:
    products = _load_products()
    featured = products[:4]
    return render_template(
        "home.html",
        page_title="Buy Original Phones & Laptops in Ghana",
        meta_description="Browse original phones and laptops in Ghana. View prices and contact the seller on WhatsApp.",
        featured_products=featured,
    )


@app.get("/products")
def products() -> str:
    all_products = _load_products()
    return render_template(
        "products.html",
        page_title="Products - Phones & Laptops in Ghana",
        meta_description="Browse phones and laptops for sale in Ghana. View details and contact the seller on WhatsApp.",
        products=all_products,
    )


@app.get("/product/<int:product_id>")
def product_detail(product_id: int) -> str:
    product = _get_product_by_id(product_id)
    if product is None:
        abort(404)

    return render_template(
        "product_detail.html",
        page_title=f"{product.name} Price in Ghana",
        meta_description=f"Buy {product.name} in Ghana. {product.specs}. Contact seller on WhatsApp.",
        product=product,
        whatsapp_url=_build_whatsapp_url(product.name),
    )


if __name__ == "__main__":
    app.run(debug=True)
