from google import genai

# O cliente lê a chave da variável de ambiente GEMINI_API_KEY
client = genai.Client()

MODELO = "gemini-3.5-flash"

resposta = client.models.generate_content(
    model=MODELO,
    contents="Responda em uma frase: para que serve um sistema de gerenciamento de academia?",
)
print(resposta.text)