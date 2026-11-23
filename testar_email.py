import os
import smtplib

usuario = os.environ.get("EMAIL_HOST_USER", "")
senha = os.environ.get("EMAIL_HOST_PASSWORD", "")
print(f"Usuário: [{usuario}]  |  tamanho da senha: {len(senha)}")


def tentar(nome, abrir):
    print(f"\n=== {nome} ===")
    try:
        servidor = abrir()
        servidor.login(usuario, senha)
        print("LOGIN OK")
        servidor.quit()
    except Exception as erro:
        print("FALHOU:", type(erro).__name__, erro)


def porta_587():
    s = smtplib.SMTP("smtp.gmail.com", 587, timeout=20)
    s.ehlo()
    s.starttls()
    s.ehlo()
    return s


def porta_465():
    s = smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20)
    s.ehlo()
    return s


tentar("Porta 587 (STARTTLS)", porta_587)
tentar("Porta 465 (SSL)", porta_465)