"""Attach a client-side toast notification to an htmx response.

`static/js/app.js` listens for the `toast` event, which htmx dispatches
automatically whenever a response carries an `HX-Trigger` header shaped
like `{"toast": {"message": ..., "type": ...}}`.
"""
from __future__ import annotations

import json

from fasthtml.common import FtResponse


def toast_response(content, message: str, kind: str = "success", status_code: int = 200):
    payload = json.dumps({"toast": {"message": message, "type": kind}})
    return FtResponse(content, status_code=status_code, headers={"HX-Trigger": payload})
