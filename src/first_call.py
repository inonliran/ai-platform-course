import time
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()                     # reads ANTHROPIC_API_KEY from .env
client = Anthropic()

start = time.time()
r = client.messages.create(
    model="claude-haiku-5-5",     # cheapest, fastest model
    max_tokens=300,               # caps answer length (and cost)
    messages=[{"role": "user", "content": "What is NIST control AC-2 about?"}],
)
seconds = round(time.time() - start, 2)

# the response can contain several blocks (e.g. thinking + text); print only text
for block in r.content:
    if block.type == "text":
        print(block.text)

print("-----")
print("input tokens:", r.usage.input_tokens)
print("output tokens:", r.usage.output_tokens)
print("seconds:", seconds)