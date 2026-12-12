from notify import send_event

ok, detail = send_event(
    "http://127.0.0.1:9000/agents/phonepe/events",
    {"event": "test", "message": "hello"},
)
print(ok, detail)