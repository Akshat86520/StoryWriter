from google import genai

print("Starting Gemini test...")

client = genai.Client(
    api_key="AIzaSyCZAiRET7F89hnkF3zHgVi6UrQ-izkWXw8"
)

print("✅ Gemini client created")

response = client.models.generate_content(
    model="models/gemini-flash-latest",
    contents="Write one short sentence about hope."
)

print("Gemini response:")
print(response.text)
