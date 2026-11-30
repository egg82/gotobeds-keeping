"""`python -m gotobeds_app.api`: the api pods' server on :8080 (api/app.py)."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("gotobeds_app.api.app:create_app", factory=True, host="0.0.0.0", port=8080, proxy_headers=True)
