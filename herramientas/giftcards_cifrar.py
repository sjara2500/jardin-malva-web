#!/usr/bin/env python3
"""Protege con contraseña la página interna de giftcards (public/giftcards.html).

La web no tiene servidor, así que la página se publica cifrada: el navegador
pide la contraseña, deriva una clave (PBKDF2-SHA256) y descifra la herramienta
(AES-GCM 256). Sin la contraseña, el archivo publicado no deja ver ni usar el
generador. La contraseña nunca se guarda en el repositorio.

Uso (la contraseña se pide por teclado o se lee de la variable GIFTCARDS_CLAVE):

  # Publicar o cambiar la contraseña: cifra la fuente y escribe public/giftcards.html
  python3 herramientas/giftcards_cifrar.py cifrar /ruta/fuera/del/repo/giftcards-fuente.html

  # Recuperar la fuente para editarla (desde lo publicado y la contraseña actual)
  python3 herramientas/giftcards_cifrar.py descifrar /ruta/fuera/del/repo/giftcards-fuente.html

El repositorio es público: la fuente sin cifrar NO se sube nunca.
Requiere: pip install cryptography
"""
import base64
import getpass
import hashlib
import json
import os
import re
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLICADA = os.path.join(RAIZ, "public", "giftcards.html")
ITERACIONES = 600_000

SOBRE = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Giftcards · Jardín Malva</title>
<link rel="icon" href="/assets/favicon.png">
<style>
@font-face{font-family:"Cormorant Garamond";src:url(/assets/fonts/cormorant.woff2) format("woff2");font-weight:400 600;font-display:swap}
@font-face{font-family:"DM Sans";src:url(/assets/fonts/dmsans.woff2) format("woff2");font-weight:400 500;font-display:swap}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;background:#263D32;color:#F5F0E6;font:16px/1.5 "DM Sans",system-ui,sans-serif}
main{width:100%;max-width:380px;text-align:center}
main.oculto{visibility:hidden}
img{width:148px;height:148px;border-radius:50%;object-fit:cover;box-shadow:0 0 0 8px #263D32,0 0 0 9px rgba(245,240,230,.45)}
h1{font:600 38px/1.1 "Cormorant Garamond",Georgia,serif;margin:22px 0 4px}
p{margin:0 0 22px;color:#cfd7c8}
label{display:block;text-align:left;font-weight:500;margin-bottom:6px}
input[type=password]{width:100%;font:inherit;font-size:16px;padding:12px 14px;border-radius:10px;border:1.5px solid rgba(245,240,230,.4);background:#1d3027;color:#F5F0E6}
.recordar{display:flex;gap:10px;align-items:center;justify-content:flex-start;margin:14px 0 18px;font-size:15px;color:#cfd7c8}
.recordar input{width:20px;height:20px;accent-color:#B49AAF}
button{width:100%;min-height:46px;border:0;border-radius:999px;background:#F5F0E6;color:#263D32;font:600 16px "DM Sans",system-ui,sans-serif;cursor:pointer}
button:disabled{opacity:.6}
#error{min-height:1.5em;margin:14px 0 0;color:#e6c9df}
:focus-visible{outline:3px solid #B49AAF;outline-offset:2px}
</style>
</head>
<body>
<main id="caja" class="oculto">
<img src="/assets/giftcard-logo-navidad.jpg" alt="Jardín Malva">
<h1>Giftcards</h1>
<p>Uso interno del equipo</p>
<form id="f">
<label for="clave">Contraseña</label>
<input id="clave" type="password" autocomplete="current-password" required>
<label class="recordar"><input type="checkbox" id="rec" checked> Recordar en este dispositivo</label>
<button id="entrar">Entrar</button>
<p id="error" role="alert"></p>
</form>
</main>
<script id="gc-datos" type="application/json">__DATOS__</script>
<script>
(()=>{
  if(location.protocol==='http:'&&!/^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname)){location.replace('https://'+location.host+location.pathname);return}
  const D=JSON.parse(document.getElementById('gc-datos').textContent),K='jm-gc-key';
  const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
  const b64=u=>btoa(String.fromCharCode(...new Uint8Array(u)));
  const caja=document.getElementById('caja'),err=document.getElementById('error'),btn=document.getElementById('entrar');
  const mostrar=()=>{caja.classList.remove('oculto');document.getElementById('clave').focus()};
  if(!window.crypto||!crypto.subtle){mostrar();err.textContent='Este navegador no puede abrir la página. Prueba con Chrome o Safari actualizados.';btn.disabled=true;return}
  const abrir=async k=>new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(D.i)},k,bytes(D.d)));
  const listo=new Promise(r=>document.readyState==='complete'?r():addEventListener('load',r,{once:true}));
  const pintar=async h=>{await listo;document.open();document.write(h);document.close()};
  (async()=>{
    try{const v=JSON.parse(localStorage.getItem(K)||'null');
      if(v&&v.s===D.s){const k=await crypto.subtle.importKey('raw',bytes(v.k),'AES-GCM',false,['decrypt']);await pintar(await abrir(k));return}}
    catch(e){try{localStorage.removeItem(K)}catch(x){}}
    mostrar();
  })();
  document.getElementById('f').addEventListener('submit',async e=>{
    e.preventDefault();err.textContent='';btn.disabled=true;btn.textContent='Abriendo…';
    try{
      const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(document.getElementById('clave').value),'PBKDF2',false,['deriveKey']);
      const k=await crypto.subtle.deriveKey({name:'PBKDF2',salt:bytes(D.s),iterations:D.n,hash:'SHA-256'},base,{name:'AES-GCM',length:256},true,['decrypt']);
      const h=await abrir(k);
      if(document.getElementById('rec').checked){try{localStorage.setItem(K,JSON.stringify({s:D.s,k:b64(await crypto.subtle.exportKey('raw',k))}))}catch(x){}}
      await pintar(h);
    }catch(x){err.textContent='Contraseña incorrecta.';btn.disabled=false;btn.textContent='Entrar'}
  });
})();
</script>
</body>
</html>
"""


def clave():
    c = os.environ.get("GIFTCARDS_CLAVE") or getpass.getpass("Contraseña: ")
    if len(c) < 8:
        sys.exit("La contraseña debe tener al menos 8 caracteres.")
    return c


def derivar(c, sal):
    return hashlib.pbkdf2_hmac("sha256", c.encode("utf-8"), sal, ITERACIONES, 32)


def cifrar(fuente):
    html = open(fuente, encoding="utf-8").read()
    if "gc-datos" in html:
        sys.exit("Ese archivo ya es la página cifrada: pasa la fuente sin cifrar.")
    c = clave()
    sal, iv = os.urandom(16), os.urandom(12)
    datos = AESGCM(derivar(c, sal)).encrypt(iv, html.encode("utf-8"), None)
    enc = lambda b: base64.b64encode(b).decode()
    blob = json.dumps({"s": enc(sal), "i": enc(iv), "d": enc(datos), "n": ITERACIONES})
    with open(PUBLICADA, "w", encoding="utf-8") as f:
        f.write(SOBRE.replace("__DATOS__", blob.replace("<", "\\u003c")))
    print(f"Escrito {PUBLICADA} ({len(html)} caracteres cifrados).")


def descifrar(destino):
    pub = open(PUBLICADA, encoding="utf-8").read()
    m = re.search(r'<script id="gc-datos" type="application/json">(.*?)</script>', pub, re.S)
    if not m:
        sys.exit("public/giftcards.html no es una página cifrada.")
    d = json.loads(m.group(1))
    dec = base64.b64decode
    try:
        html = AESGCM(derivar(clave(), dec(d["s"]))).decrypt(dec(d["i"]), dec(d["d"]), None)
    except Exception:
        sys.exit("Contraseña incorrecta.")
    if os.path.abspath(destino).startswith(RAIZ + os.sep):
        sys.exit("Guarda la fuente fuera del repositorio: el repositorio es público.")
    open(destino, "wb").write(html)
    print(f"Fuente recuperada en {destino}.")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("cifrar", "descifrar"):
        sys.exit(__doc__)
    (cifrar if sys.argv[1] == "cifrar" else descifrar)(sys.argv[2])
