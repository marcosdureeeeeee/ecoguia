"""EcoGuía IA - servidor local (Flask + Ollama).

Sin RAG: el sistema elige 1-2 fichas temáticas por palabras clave
(o por el botón de tema) y las inyecta como CONTEXTO al modelo.
"""
import json
import re
import time
import unicodedata
from pathlib import Path

import requests
from flask import Flask, jsonify, request, send_from_directory

BASE = Path(__file__).parent
OLLAMA_URL = "http://localhost:11434/api/chat"
MODELO = "ecoguia"          # creado con: ollama create ecoguia -f Modelfile
MAX_FICHAS = 2
MAX_HISTORIAL = 6           # mensajes previos que se reenvían al modelo

app = Flask(__name__, static_folder="static")

TEMAS = {
    "separar": "Separar en casa",
    "compost": "Compost",
    "reciclar": "Reciclar",
    "especiales": "Aceite, pilas y electrónicos",
    "quema": "No quemar",
    "normativa": "Leyes",
}

@app.route("/")
def index():
    return send_from_directory(BASE, "index.html")

def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", texto)


def cargar_fichas():
    fichas = []
    for ruta in sorted((BASE / "fichas").glob("*.md")):
        crudo = ruta.read_text(encoding="utf-8")
        _, meta, cuerpo = crudo.split("---", 2)
        datos = {}
        for linea in meta.strip().splitlines():
            clave, _, valor = linea.partition(":")
            datos[clave.strip()] = valor.strip()
        fichas.append({
            "titulo": datos.get("titulo", ruta.stem),
            "tema": datos.get("tema", ""),
            "palabras": [normalizar(p).strip() for p in datos.get("palabras", "").split(",") if p.strip()],
            "actualizado": datos.get("actualizado", ""),
            "texto": cuerpo.strip(),
        })
    return fichas


FICHAS = cargar_fichas()


def elegir_fichas(pregunta: str, tema: str | None):
    q = " " + normalizar(pregunta) + " "
    puntajes = []
    for f in FICHAS:
        puntos = sum(1 for p in f["palabras"] if f" {p} " in q or p in q)
        if tema and f["tema"] == tema:
            puntos += 2
        if puntos:
            puntajes.append((puntos, f))
    puntajes.sort(key=lambda x: -x[0])
    return [f for _, f in puntajes[:MAX_FICHAS]]


def registrar(pregunta, tema, fichas, ok):
    """Registro anónimo (sin IP ni identificadores) para detectar temas faltantes."""
    linea = {
        "ts": int(time.time()),
        "tema": tema,
        "fichas": [f["titulo"] for f in fichas],
        "sin_ficha": not fichas,
        "ok": ok,
        "pregunta": pregunta[:300],
    }
    with open(BASE / "logs" / "consultas.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(linea, ensure_ascii=False) + "\n")


@app.get("/")
def inicio():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/temas")
def temas():
    return jsonify(TEMAS)


@app.post("/api/chat")
def chat():
    datos = request.get_json(force=True) or {}
    pregunta = (datos.get("message") or "").strip()[:500]
    tema = datos.get("topic")
    historial = datos.get("history") or []
    if not pregunta:
        return jsonify({"error": "Escribí una pregunta."}), 400

    fichas = elegir_fichas(pregunta, tema)
    if fichas:
        contexto = "\n\n".join(
            f"[Ficha: {f['titulo']} | actualizada {f['actualizado']}]\n{f['texto']}" for f in fichas
        )
    else:
        contexto = "(No hay información verificada sobre este tema.)"

    mensajes = [{"role": "system", "content": "CONTEXTO:\n" + contexto}]
    for m in historial[-MAX_HISTORIAL:]:
        if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            mensajes.append({"role": m["role"], "content": m["content"][:1000]})
    mensajes.append({"role": "user", "content": pregunta})

    try:
        r = requests.post(
            OLLAMA_URL,
            json={"model": MODELO, "messages": mensajes, "stream": False},
            timeout=180,
        )
        r.raise_for_status()
        respuesta = r.json()["message"]["content"].strip()
    except requests.RequestException:
        registrar(pregunta, tema, fichas, False)
        return jsonify({"error": "El asistente no está disponible. ¿Está corriendo Ollama?"}), 503

    registrar(pregunta, tema, fichas, True)
    return jsonify({"answer": respuesta, "sources": [f["titulo"] for f in fichas]})


if __name__ == "__main__":
    # host 0.0.0.0 para acceder desde celulares en la misma red WiFi
    app.run(host="0.0.0.0", port=5000, debug=False)
