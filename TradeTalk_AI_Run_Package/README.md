# TradeTalk AI - Smart E-commerce Negotiation System

This package contains a complete role-based e-commerce negotiation web app.

## Main Flask App

1. Open a terminal in this folder.
2. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install requirements:

```powershell
pip install -r requirements.txt
```

4. Run the application:

```powershell
python app.py
```

5. Open:

```text
http://127.0.0.1:5000/
```

Admin login now includes a "Create admin account" link. User login includes a "Create user account" link.

## No-Install Preview Server

If Flask installation is not available, run:

```powershell
python preview_server.py
```

Then open:

```text
http://127.0.0.1:5000/
```

## Notes

- First page shows role selection: Login as User or Login as Admin.
- Create a user account from the user login page.
- Create the first admin from the admin login page if no admin exists.
- Product images are fetched dynamically with product/category query-based Unsplash URLs, so internet access is needed for catalog visuals.
- Dashboard charts use Chart.js from a CDN.
