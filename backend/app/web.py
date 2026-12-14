from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

BASE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE / "templates"))
# Same origin hai, isliye browser ka JS relative path se API bulata hai
templates.env.globals["api_base"] = "/api/v1"

router = APIRouter(include_in_schema=False)

PAGES = {
    "/login": "login.html",
    "/signup": "signup.html",
    "/app": "app_home.html",
    "/shop": "shop.html",
    "/purchases": "purchases.html",
    "/admin/products": "admin_products.html",
    "/admin/inventory": "admin_inventory.html",
    "/admin/bills": "admin_bills.html",
    "/admin/analytics": "analytics.html",
}


@router.get("/")
def home():
    return RedirectResponse("/login")


def _page(template: str):
    def view(request: Request):
        return templates.TemplateResponse(request, template)
    return view


for _path, _template in PAGES.items():
    router.add_api_route(_path, _page(_template), methods=["GET"])
