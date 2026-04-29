from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from flask import Flask, abort, redirect, render_template, request, session, url_for


BASE_DIR = Path(__file__).resolve().parent
PRODUCTS_FILE = BASE_DIR / "products.json"

SELLER_PHONE_E164_NO_PLUS = "233501234567"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)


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


def _load_products_raw() -> list[dict]:
    raw = json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("products.json must contain a list")
    return [item for item in raw if isinstance(item, dict)]


def _save_products_raw(products: list[dict]) -> None:
    PRODUCTS_FILE.write_text(
        json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _next_product_id(products: list[dict]) -> int:
    max_id = 0
    for p in products:
        try:
            max_id = max(max_id, int(p.get("id", 0)))
        except (TypeError, ValueError):
            continue
    return max_id + 1


def _get_product_by_id(product_id: int) -> Product | None:
    for product in _load_products():
        if product.id == product_id:
            return product
    return None


def _build_whatsapp_message_url(message: str) -> str:
    encoded_message = quote(message, safe="")
    return f"https://wa.me/{SELLER_PHONE_E164_NO_PLUS}?text={encoded_message}"


def _build_whatsapp_product_url(product_name: str) -> str:
    return _build_whatsapp_message_url(f"Hello, I want to buy {product_name}")


def _require_admin() -> bool:
    return bool(session.get("is_admin"))


@app.get("/")
def home() -> str:
    products = _load_products()
    featured = products[:4]
    return render_template(
        "home.html",
        page_title="Buy Original iPhones & Laptops from Big Ramy",
        meta_description="Buy original iPhones and laptops from Big Ramy Electronics in Kumasi Bantama. Contact on WhatsApp.",
        featured_products=featured,
        hero_whatsapp_url=_build_whatsapp_message_url(
            "Hello Big Ramy, I want to buy an iPhone or laptop."
        ),
    )


@app.get("/products")
def products() -> str:
    all_products = _load_products()
    return render_template(
        "products.html",
        page_title="Products - Big Ramy Electronics",
        meta_description="Browse phones and laptops for sale. View details and contact Big Ramy Electronics on WhatsApp.",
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
        whatsapp_url=_build_whatsapp_product_url(product.name),
    )


@app.get("/admin")
def admin_dashboard():
    if not _require_admin():
        return redirect(url_for("admin_login"))

    products_raw = _load_products_raw()
    products_raw.sort(key=lambda p: int(p.get("id", 0)))
    return render_template(
        "admin_dashboard.html",
        page_title="Dashboard - Big Ramy Electronics",
        meta_description="Admin dashboard.",
        products=products_raw,
    )


@app.get("/admin/login")
def admin_login() -> str:
    return render_template(
        "admin_login.html",
        page_title="Admin Login",
        meta_description="Admin login.",
    )


@app.post("/admin/login")
def admin_login_post():
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        session["is_admin"] = True
        return redirect(url_for("admin_dashboard"))

    return (
        render_template(
            "admin_login.html",
            page_title="Admin Login",
            meta_description="Admin login.",
            error="Invalid credentials",
        ),
        401,
    )


@app.get("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))


@app.get("/admin/new")
def admin_new_product():
    if not _require_admin():
        return redirect(url_for("admin_login"))

    return render_template(
        "admin_product_form.html",
        page_title="Add Product",
        meta_description="Add product.",
        mode="new",
        product={
            "name": "",
            "price": "",
            "image": "",
            "description": "",
            "specs": "",
        },
    )


@app.post("/admin/new")
def admin_new_product_post():
    if not _require_admin():
        return redirect(url_for("admin_login"))

    products_raw = _load_products_raw()
    new_product = {
        "id": _next_product_id(products_raw),
        "name": (request.form.get("name") or "").strip(),
        "price": (request.form.get("price") or "").strip(),
        "image": (request.form.get("image") or "").strip(),
        "description": (request.form.get("description") or "").strip(),
        "specs": (request.form.get("specs") or "").strip(),
    }
    products_raw.append(new_product)
    _save_products_raw(products_raw)
    return redirect(url_for("admin_dashboard"))


@app.get("/admin/edit/<int:product_id>")
def admin_edit_product(product_id: int):
    if not _require_admin():
        return redirect(url_for("admin_login"))

    products_raw = _load_products_raw()
    product = next((p for p in products_raw if int(p.get("id", 0)) == product_id), None)
    if product is None:
        abort(404)

    return render_template(
        "admin_product_form.html",
        page_title="Edit Product",
        meta_description="Edit product.",
        mode="edit",
        product=product,
    )


@app.post("/admin/edit/<int:product_id>")
def admin_edit_product_post(product_id: int):
    if not _require_admin():
        return redirect(url_for("admin_login"))

    products_raw = _load_products_raw()
    updated = False
    for p in products_raw:
        if int(p.get("id", 0)) != product_id:
            continue
        p["name"] = (request.form.get("name") or "").strip()
        p["price"] = (request.form.get("price") or "").strip()
        p["image"] = (request.form.get("image") or "").strip()
        p["description"] = (request.form.get("description") or "").strip()
        p["specs"] = (request.form.get("specs") or "").strip()
        updated = True
        break

    if not updated:
        abort(404)

    _save_products_raw(products_raw)
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/delete/<int:product_id>")
def admin_delete_product(product_id: int):
    if not _require_admin():
        return redirect(url_for("admin_login"))

    products_raw = _load_products_raw()
    products_raw = [p for p in products_raw if int(p.get("id", 0)) != product_id]
    _save_products_raw(products_raw)
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
