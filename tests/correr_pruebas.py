"""Banco de pruebas de EcoGuía IA. Requiere app.py corriendo en localhost:5000.

Uso: python tests/correr_pruebas.py
Genera tests/informe.md con el % de respuestas correctas (meta: >= 85% de 30 preguntas).
Ampliar preguntas.json hasta 30 casos.
"""
import json
from pathlib import Path

import requests

AQUI = Path(__file__).parent
casos = json.loads((AQUI / "preguntas.json").read_text(encoding="utf-8"))
filas, aciertos = [], 0

for c in casos:
    r = requests.post("http://localhost:5000/api/chat", json={"message": c["pregunta"]}, timeout=200)
    respuesta = r.json().get("answer", "") if r.ok else ""
    bajo = respuesta.lower()
    ok_incluye = any(t.lower() in bajo for t in c["debe_incluir_alguna"])
    ok_excluye = not any(t.lower() in bajo for t in c["no_debe_incluir"])
    ok = ok_incluye and ok_excluye
    aciertos += ok
    filas.append(f"| {c['id']} | {c['pregunta']} | {'✅' if ok else '❌'} | {respuesta[:120].replace(chr(10), ' ')} |")
    print(c["id"], "OK" if ok else "FALLA")

pct = 100 * aciertos / len(casos)
informe = (
    f"# Informe de pruebas EcoGuía IA\n\nAciertos: {aciertos}/{len(casos)} ({pct:.0f}%). Meta: >= 85%.\n\n"
    "| # | Pregunta | Resultado | Respuesta (inicio) |\n|---|---|---|---|\n" + "\n".join(filas) + "\n"
)
(AQUI / "informe.md").write_text(informe, encoding="utf-8")
print(f"\n{aciertos}/{len(casos)} = {pct:.0f}%")
