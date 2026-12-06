"""Request validation self-check for handle_run (no network). Run: python test_research.py"""
import json

from research import MAX_BODY_BYTES, MAX_TOPIC_LEN, handle_run

assert handle_run(b"x" * (MAX_BODY_BYTES + 1))[0] == 413
assert handle_run(b"{not json")[0] == 400
assert handle_run(b"\xff\xfe")[0] == 400
assert handle_run(b"[]")[0] == 400                      # body must be an object
assert handle_run(b"{}")[0] == 400                      # missing topic
assert handle_run(json.dumps({"topic": "   "}).encode())[0] == 400
assert handle_run(json.dumps({"topic": "a" * (MAX_TOPIC_LEN + 1)}).encode())[0] == 400
print("ok: request validation")
