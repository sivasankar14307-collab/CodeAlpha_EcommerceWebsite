# MyShop — Flask E-commerce (single-command run)

A simple Flask store: product listing with images, categories, cart, register/login,
and a built-in "Add Product" page (no separate admin panel needed).

## Setup (Windows, VS Code terminal)

1. Unzip this folder and open it in VS Code.

2. Create and activate a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate
   ```
   If activation is blocked, run once:
   ```
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Run it — just one command:
   ```
   python app.py
   ```
   This automatically creates the database (`myshop.db`) the first time it runs.

5. Open your browser to:
   ```
   http://127.0.0.1:5000/
   ```

## How to use it

1. Click **Register** and create an account (you'll be logged in automatically).
2. Once logged in, click **Add Product** in the nav bar.
3. Fill in name, category (type any name — it's created automatically if new),
   description, price, stock, and upload an image.
4. Submit — the product appears on the home page immediately.
5. Click **Add to Cart** on any product, then check **Cart** to see it.
6. On the cart page, click **Place Order** to check out — this creates an order,
   clears your cart, and shows an order confirmation.
7. Click **My Orders** in the nav bar any time to see your past orders.

## File structure

- `app.py` — the whole backend: routes, database models, cart logic, auth. One file, like the video.
- `templates/` — HTML pages (Jinja2 templates), all extending `base.html` for the shared nav bar.
- `static/css/style.css` — all styling.
- `static/js/script.js` — placeholder for any future JS (currently just a console log).
- `static/uploads/` — where uploaded product images are saved.
- `myshop.db` — the SQLite database, created automatically on first run.

## Notes

- The cart is stored per-browser-session (via cookies) — no login required to add things to cart.
- Any logged-in user can add products via `/add-product` — there's no separate admin role in this simple version. Ask if you want that added (e.g. only a specific user can add products).
- To start fresh, just delete `myshop.db` and restart `python app.py` — it'll recreate an empty database.
