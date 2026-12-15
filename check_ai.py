from google import genai

client = genai.Client()  # finds your key in the GEMINI_API_KEY setting automatically
reply = client.models.generate_content(
    model="gemini-4-hydrogen",
    contents="Say hello to a youth football coach in one sentence.",
)
print(reply.text)