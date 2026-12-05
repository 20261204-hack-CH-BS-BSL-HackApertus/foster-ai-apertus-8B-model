"""Single-user, loopback-only chat completion endpoint for the Foster invoice runner."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from config import Config, LOOPBACK

from model import ContextLimit, MAX_OUTPUT_TOKENS, MODEL_ID, REVISION, NativeModel

MAX_REQUEST_BYTES = 96 * 1024


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate_json_keys")
    return result


def read_request(raw):
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if type(data) is not dict or data.keys() != {"model", "temperature", "max_tokens", "stream", "messages"}:
        raise ValueError("invalid_request")
    limit = data["max_tokens"]
    if (data["model"] != MODEL_ID or type(data["temperature"]) not in {int, float}
            or data["temperature"] != 0 or data["stream"] is not False
            or type(limit) is not int or not 1 <= limit <= MAX_OUTPUT_TOKENS):
        raise ValueError("invalid_request")
    messages = data["messages"]
    if not isinstance(messages, list) or len(messages) != 2:
        raise ValueError("invalid_messages")
    for role, message in zip(("system", "user"), messages):
        if (type(message) is not dict or message.keys() != {"role", "content"} or message["role"] != role
                or not isinstance(message["content"], str) or not message["content"].strip()):
            raise ValueError("invalid_messages")
        message["content"].encode("utf-8", errors="strict")
    return messages, limit


class InvoiceHandler(BaseHTTPRequestHandler):
    server_version = "foster"
    sys_version = ""
    timeout = 15

    def log_message(self, format, *args):
        # Paths, request lines, client text and query strings are never logged.
        pass

    def reply(self, status, record):
        body = json.dumps(record, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        self.wfile.write(body)

    def error(self, status, code):
        self.reply(status, {"error": {"code": code}})

    def trusted_origin(self):
        return (self.headers.get_all("Host") == [f"{LOOPBACK}:{self.server.server_port}"]
                and "Origin" not in self.headers and "Sec-Fetch-Site" not in self.headers)

    def do_GET(self):
        if not self.trusted_origin():
            return self.error(403, "untrusted_origin")
        if self.path != "/health":
            return self.error(404, "unknown_path")
        self.reply(200, {"status": "ready", "model": MODEL_ID, "revision": REVISION})

    def do_POST(self):
        if not self.trusted_origin():
            return self.error(403, "untrusted_origin")
        if self.path != "/v1/chat/completions":
            return self.error(404, "unknown_path")
        if "Transfer-Encoding" in self.headers or self.headers.get_content_type() != "application/json":
            return self.error(415, "unsupported_body")
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 10:
            return self.error(411, "invalid_content_length")
        length = int(lengths[0])
        if length > MAX_REQUEST_BYTES:
            return self.error(413, "request_too_large")
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("short_body")
            messages, limit = read_request(body)
        except (ValueError, RecursionError, OSError):
            return self.error(400, "invalid_request")
        try:
            content, reason, prompt_tokens, completion_tokens = self.server.backend.generate(messages, limit)
        except ContextLimit:
            return self.error(400, "context_length_exceeded")
        except Exception:
            return self.error(500, "model_failed")
        self.reply(200, {
            "object": "chat.completion", "model": MODEL_ID,
            "choices": [{"index": 0, "finish_reason": reason,
                         "message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                      "total_tokens": prompt_tokens + completion_tokens},
        })


def make_server(model, port=0):
    server = HTTPServer((LOOPBACK, port), InvoiceHandler)
    server.backend = model
    return server


def main():
    config = Config.from_env()
    model = NativeModel(config.snapshot)
    with make_server(model, config.port) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
