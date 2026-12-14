"""Tiny demo service used as the pipeline's build target.

Standard library only, so the image has no third-party dependencies to
vulnerability-scan beyond the base image itself. The point of this repo is
the pipeline around the service, not the service.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


def health_payload() -> dict:
    return {"status": "ok", "service": "secure-ci-pipeline-demo"}


def root_payload() -> dict:
    return {
        "service": "secure-ci-pipeline-demo",
        "message": "Built, scanned, SBOM'd, and signed by the secure pipeline.",
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path == "/healthz":
            body, status = health_payload(), 200
        elif self.path == "/":
            body, status = root_payload(), 200
        else:
            body, status = {"error": "not found"}, 404
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args) -> None:  # noqa: A002 - http.server API
        pass


def main() -> None:
    port = int(os.environ.get("PORT", "8080"))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
