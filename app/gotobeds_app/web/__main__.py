"""`python -m gotobeds_app.web`: the web pods' server on :8080 (web/app.py)."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("gotobeds_app.web.app:create_app", factory=True, host="0.0.0.0", port=8080, proxy_headers=True)
