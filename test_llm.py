from llm import MODEL, _client

print("Model in .env:", repr(MODEL))
print("Base URL:", _client.base_url)

print("\nModels your key can use:")
try:
    for m in _client.models.list().data:
        print(" -", m.id)
except Exception as error:
    print("Could not list models:", type(error).__name__, error)

print("\nTrying one call...")
try:
    reply = _client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Say hi in three words."}],
    )
    print("OK:", reply.choices[0].message.content)
except Exception as error:
    print("FAILED:", type(error).__name__, error)