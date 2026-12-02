#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ASISTENTE DE CARPETA · IA LOCAL  (versión 1.0, diciembre de 2026)
Ejercicios de «Ollama × R-LLM Studio»: https://majesus.github.io/ollama-studio/

Qué hace
  Abre en tu navegador una página (http://127.0.0.1:8765) desde la que un modelo
  de lenguaje que se ejecuta en tu propio equipo (Ollama, LM Studio, Msty, Jan…)
  puede LEER los archivos de UNA carpeta que tú eliges, RESUMIR varios correos
  en un CSV y PROPONER cambios en archivos, que solo se guardan si los confirmas.

Cómo se usa
  Windows:  doble clic en este archivo, o en una terminal:   py asistente_carpeta.py
  macOS:    en Terminal:                                     python3 asistente_carpeta.py
  Para terminar: cierra la ventana negra (o pulsa Ctrl + C en ella).

Garantías de seguridad (las impone este programa, no el modelo)
  · Solo escucha en 127.0.0.1: nadie de tu red ni de internet puede conectarse.
  · Solo ve los archivos del primer nivel de la carpeta elegida (no subcarpetas).
  · Rechaza carpetas amplias o del sistema (disco completo, carpeta personal,
    Escritorio, Documentos, Descargas, raíz de OneDrive, Windows, Archivos de programa).
  · Nunca borra archivos. Antes de sustituir uno, guarda una copia en _copias_seguridad.
  · Ningún archivo se escribe sin que pulses «Confirmar» en la página.
  · Anota cada acción en _registro_asistente.txt, dentro de la carpeta.
  · Muestra siempre la ruta completa de la carpeta y permite abrirla o copiarla.
  · Solo usa la biblioteca estándar de Python: no instala nada ni envía datos a internet.
"""

import base64
import csv
import datetime as _dt
import difflib
import email
import email.policy
import io
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION = "1.1"
HOST = "127.0.0.1"
PUERTOS = list(range(8765, 8776))
DIR_SCRIPT = Path(__file__).resolve().parent
CONFIG = DIR_SCRIPT / "asistente_carpeta_config.json"
EXT_LECTURA = {".txt", ".md", ".csv", ".tsv", ".eml", ".json", ".html", ".htm", ".xml", ".log", ".docx"}
EXT_ESCRITURA = {".txt", ".md", ".csv", ".json", ".html"}
MAX_ARCHIVOS = 300
MAX_BYTES = 400_000          # tamaño máximo de archivo que se lee
MAX_CHARS_MODELO = 8_000     # caracteres de un archivo que se envían al modelo
TOKEN = secrets.token_urlsafe(24)

PROVEEDORES = {
    "ollama":   {"nombre": "Ollama",    "url": "http://127.0.0.1:11434/v1"},
    "lmstudio": {"nombre": "LM Studio", "url": "http://127.0.0.1:1234/v1"},
    "msty":     {"nombre": "Msty",      "url": "http://127.0.0.1:10000/v1"},
    "jan":      {"nombre": "Jan",       "url": "http://127.0.0.1:1337/v1"},
    "otro":     {"nombre": "Otro (compatible con OpenAI)", "url": "http://127.0.0.1:8080/v1"},
}

ESTADO = {"carpeta": None, "proveedor": "ollama", "url": PROVEEDORES["ollama"]["url"],
          "modelo": "", "clave": ""}
CERROJO = threading.Lock()

# Sin proxy para las llamadas al modelo local (evita que un proxy corporativo las desvíe).
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


# --------------------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------------------
def ahora():
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def guardar_config():
    try:
        datos = {k: ESTADO[k] for k in ("proveedor", "url", "modelo")}
        datos["carpeta"] = str(ESTADO["carpeta"]) if ESTADO["carpeta"] else ""
        CONFIG.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def cargar_config():
    try:
        datos = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    for k in ("proveedor", "url", "modelo"):
        if isinstance(datos.get(k), str):
            ESTADO[k] = datos[k]
    if datos.get("carpeta"):
        ok, _ = validar_carpeta(datos["carpeta"])
        if ok:
            ESTADO["carpeta"] = Path(datos["carpeta"]).resolve()


def registrar(texto):
    """Anota una acción en _registro_asistente.txt dentro de la carpeta de trabajo."""
    carpeta = ESTADO["carpeta"]
    if not carpeta:
        return
    try:
        with open(carpeta / "_registro_asistente.txt", "a", encoding="utf-8") as f:
            f.write(f"[{ahora()}] {texto}\n")
    except OSError:
        pass


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


# --------------------------------------------------------------------------------------
# Carpeta: validación y acceso acotado
# --------------------------------------------------------------------------------------
def carpetas_prohibidas():
    casa = Path.home()
    lista = [casa]
    for nombre in ("Desktop", "Escritorio", "Documents", "Documentos", "Downloads", "Descargas",
                   "OneDrive", "Pictures", "Imágenes", "Music", "Música", "Videos", "Vídeos",
                   "Library", "AppData"):
        lista.append(casa / nombre)
    for var in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer", "SystemRoot", "ProgramFiles",
                "ProgramFiles(x86)", "ProgramData", "APPDATA", "LOCALAPPDATA", "USERPROFILE"):
        if os.environ.get(var):
            lista.append(Path(os.environ[var]))
    for p in ("C:\\Windows", "C:\\Program Files", "C:\\Program Files (x86)", "C:\\Users",
              "/", "/etc", "/usr", "/bin", "/var", "/System", "/Applications", "/Users", "/home"):
        lista.append(Path(p))
    salida = set()
    for p in lista:
        try:
            salida.add(str(p.resolve()).lower())
        except OSError:
            pass
    return salida


def validar_carpeta(ruta):
    try:
        p = Path(str(ruta).strip().strip('"')).expanduser().resolve()
    except (OSError, ValueError):
        return False, "La ruta no es válida."
    if not p.exists():
        return False, "La carpeta no existe."
    if not p.is_dir():
        return False, "La ruta indicada es un archivo, no una carpeta."
    if p.parent == p:
        return False, "No se permite usar un disco completo. Crea una carpeta solo para el ejercicio."
    if str(p).lower() in carpetas_prohibidas():
        return False, ("Esa carpeta es demasiado amplia o del sistema (por ejemplo, tu carpeta personal, "
                       "el Escritorio, Documentos o la raíz de OneDrive). Crea dentro una subcarpeta solo "
                       "para el ejercicio y copia en ella los archivos.")
    try:
        n = sum(1 for x in p.iterdir() if x.is_file())
    except OSError:
        return False, "No tengo permiso para leer esa carpeta."
    if n > MAX_ARCHIVOS:
        return False, (f"La carpeta tiene {n} archivos y el límite es {MAX_ARCHIVOS}. "
                       "Usa una carpeta más pequeña, solo con lo necesario.")
    return True, str(p)


def ruta_segura(nombre, para_escribir=False):
    """Devuelve la ruta de un archivo DENTRO de la carpeta de trabajo o lanza ValueError."""
    carpeta = ESTADO["carpeta"]
    if not carpeta:
        raise ValueError("Primero elige una carpeta de trabajo.")
    nombre = str(nombre or "").strip()
    if not nombre or nombre in (".", "..") or any(c in nombre for c in '/\\:*?"<>|') or nombre.startswith("."):
        raise ValueError(f"Nombre de archivo no permitido: «{nombre}». Usa solo un nombre, sin carpetas.")
    ruta = (carpeta / nombre).resolve()
    if ruta.parent != carpeta:
        raise ValueError("Solo se puede trabajar con archivos de la carpeta elegida.")
    ext = ruta.suffix.lower()
    if para_escribir:
        if ext not in EXT_ESCRITURA:
            raise ValueError("Solo se pueden guardar archivos " + ", ".join(sorted(EXT_ESCRITURA)) + ".")
        if ruta.name.startswith("_registro_asistente"):
            raise ValueError("El registro de acciones no se puede modificar.")
    elif ext not in EXT_LECTURA:
        raise ValueError(f"No sé leer archivos «{ext or 'sin extensión'}». Formatos admitidos: "
                         + ", ".join(sorted(EXT_LECTURA)) + ".")
    return ruta


def listar_archivos():
    carpeta = ESTADO["carpeta"]
    if not carpeta:
        return []
    salida = []
    for x in sorted(carpeta.iterdir(), key=lambda q: q.name.lower()):
        if not x.is_file() or x.name.startswith("."):
            continue
        st = x.stat()
        salida.append({
            "nombre": x.name,
            "bytes": st.st_size,
            "modificado": _dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
            "legible": x.suffix.lower() in EXT_LECTURA and st.st_size <= MAX_BYTES,
            "correo": es_correo(x),
        })
    return salida


def es_correo(ruta):
    if ruta.suffix.lower() == ".eml":
        return True
    if ruta.suffix.lower() != ".txt" or ruta.stat().st_size > MAX_BYTES:
        return False
    try:
        cabeza = ruta.read_text(encoding="utf-8", errors="replace")[:600]
    except OSError:
        return False
    return bool(re.search(r"^(De|From)\s*:", cabeza, re.M | re.I) and re.search(r"^(Asunto|Subject)\s*:", cabeza, re.M | re.I))


def leer_docx(ruta):
    with zipfile.ZipFile(ruta) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab/>", "\t", xml)
    texto = re.sub(r"<[^>]+>", "", xml)
    import html as _h
    return _h.unescape(texto).strip()


def leer_texto(nombre):
    ruta = ruta_segura(nombre)
    if not ruta.exists():
        raise ValueError(f"No existe el archivo «{nombre}» en la carpeta.")
    if ruta.stat().st_size > MAX_BYTES:
        raise ValueError(f"«{nombre}» supera {MAX_BYTES // 1000} KB; usa un archivo más pequeño.")
    ext = ruta.suffix.lower()
    if ext == ".docx":
        return leer_docx(ruta)
    datos = ruta.read_bytes()
    if ext == ".eml":
        msg = email.message_from_bytes(datos, policy=email.policy.default)
        cuerpo = msg.get_body(preferencelist=("plain", "html"))
        texto = cuerpo.get_content() if cuerpo else ""
        if cuerpo is not None and cuerpo.get_content_type() == "text/html":
            texto = re.sub(r"<[^>]+>", " ", texto)
        return (f"De: {msg.get('From', '')}\nPara: {msg.get('To', '')}\nFecha: {msg.get('Date', '')}\n"
                f"Asunto: {msg.get('Subject', '')}\n\n{texto.strip()}")
    for cod in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return datos.decode(cod)
        except UnicodeDecodeError:
            continue
    return datos.decode("utf-8", errors="replace")


def para_modelo(texto):
    if len(texto) <= MAX_CHARS_MODELO:
        return texto, False
    return texto[:MAX_CHARS_MODELO] + "\n[… texto recortado: el archivo es más largo …]", True


def cabeceras_correo(texto):
    def campo(*claves):
        for c in claves:
            m = re.search(rf"^{c}\s*:\s*(.+)$", texto, re.M | re.I)
            if m:
                return m.group(1).strip()
        return ""
    return {"remitente": campo("De", "From"), "asunto": campo("Asunto", "Subject"),
            "fecha": campo("Fecha", "Date")}


def escribir(nombre, contenido, motivo=""):
    ruta = ruta_segura(nombre, para_escribir=True)
    copia = ""
    with CERROJO:
        if ruta.exists():
            dir_copias = ESTADO["carpeta"] / "_copias_seguridad"
            dir_copias.mkdir(exist_ok=True)
            sello = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            destino = dir_copias / f"{ruta.stem}.{sello}{ruta.suffix}"
            destino.write_bytes(ruta.read_bytes())
            copia = destino.name
        cod = "utf-8-sig" if ruta.suffix.lower() == ".csv" else "utf-8"
        with open(ruta, "w", encoding=cod, newline="") as f:
            f.write(contenido)
    registrar(f"ESCRITO {ruta.name} ({len(contenido)} caracteres)"
              + (f"; copia previa en _copias_seguridad/{copia}" if copia else "; archivo nuevo")
              + (f"; motivo: {motivo}" if motivo else ""))
    return {"ok": True, "nombre": ruta.name, "copia": copia}


def abrir_carpeta_sistema(sub=""):
    """Abre la carpeta de trabajo (o su subcarpeta de copias) en el Explorador / Finder."""
    carpeta = ESTADO["carpeta"]
    if not carpeta:
        raise ValueError("Primero elige una carpeta de trabajo.")
    destino = carpeta
    if sub == "copias" and (carpeta / "_copias_seguridad").is_dir():
        destino = carpeta / "_copias_seguridad"
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(destino))  # noqa: E1101  (solo existe en Windows)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(destino)])
        else:
            subprocess.Popen(["xdg-open", str(destino)])
    except (OSError, AttributeError):
        raise ValueError("No he podido abrir la carpeta automáticamente. Usa «Copiar ruta» y pégala en la barra "
                         "de direcciones del Explorador (Windows) o en Finder → Ir → Ir a la carpeta (macOS).")
    registrar(f"ABIERTA la carpeta en el explorador de archivos ({destino.name})")
    return {"ok": True, "ruta": str(destino)}


def elegir_carpeta_dialogo():
    """Abre el selector de carpetas del sistema en un proceso aparte (funciona en Windows y macOS)."""
    codigo = ("import tkinter as tk\nfrom tkinter import filedialog\nr=tk.Tk();r.withdraw()\n"
              "try:\n r.attributes('-topmost',True)\nexcept Exception:\n pass\n"
              "p=filedialog.askdirectory(title='Elige la carpeta del ejercicio (solo esa carpeta)')\n"
              "print(p or '')\n")
    try:
        res = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        return None, "No se pudo abrir el selector. Escribe o pega la ruta de la carpeta."
    if res.returncode != 0:
        return None, "Este Python no incluye el selector de carpetas (tkinter). Escribe o pega la ruta."
    return res.stdout.strip(), ""


# --------------------------------------------------------------------------------------
# Correos ficticios de ejemplo
# --------------------------------------------------------------------------------------
CORREOS = [
    ("correo_01_pedido_retrasado.txt", "Lucía Ferrer <lucia.ferrer@example.com>", "2026-11-24 09:12",
     "Pedido 10482 sin entregar",
     "Buenos días:\n\nHice el pedido 10482 el día 14 y en la web sigue apareciendo «en preparación». "
     "Es un regalo de cumpleaños para el sábado 29. ¿Podrían decirme si llegará a tiempo? "
     "Si no es posible, prefiero cancelarlo y que me devuelvan el importe (64,90 €).\n\nGracias,\nLucía Ferrer"),
    ("correo_02_factura_empresa.txt", "Administración Talleres Ríos <admin@example.org>", "2026-11-24 10:40",
     "Solicitud de factura con datos fiscales",
     "Hola:\n\nNecesitamos la factura del pedido 10455 a nombre de Talleres Ríos, S. L., con CIF B-0000000X "
     "y domicilio en calle Ejemplo 12, Sevilla. El ticket que recibimos no sirve para nuestra contabilidad. "
     "Les rogamos que la envíen antes de fin de mes, porque cerramos el trimestre.\n\nUn saludo,\nDepartamento de Administración"),
    ("correo_03_cobro_duplicado.txt", "Marcos Vidal <m.vidal@example.net>", "2026-11-24 12:05",
     "¡Me han cobrado dos veces!",
     "En el extracto del banco aparecen dos cargos de 129,00 € del mismo día por el pedido 10490. "
     "Solo hice una compra. Quiero que me devuelvan el cargo duplicado hoy mismo; si no, presentaré una "
     "reclamación en consumo.\n\nMarcos Vidal"),
    ("correo_04_agradecimiento.txt", "Carmen Ortega <carmen.ortega@example.com>", "2026-11-24 16:30",
     "Gracias por la atención",
     "Solo quería dar las gracias a la persona que me atendió por teléfono ayer. Me resolvió el cambio de "
     "talla en cinco minutos y el paquete ya ha llegado. Seguiré comprando en su tienda.\n\nCarmen"),
    ("correo_05_producto_defectuoso.txt", "Iván Molina <ivan.molina@example.org>", "2026-11-25 08:47",
     "Hervidor que se calienta por fuera",
     "El hervidor eléctrico del pedido 10471 se calienta muchísimo por la base y huele a plástico quemado. "
     "Lo he desenchufado y no lo voy a usar. Me parece peligroso. ¿Cómo lo devuelvo? Adjunto fotos en otro correo.\n\nIván Molina"),
    ("correo_06_consulta_tallas.txt", "Ana Beltrán <ana.beltran@example.com>", "2026-11-25 11:20",
     "Duda sobre tallas de la chaqueta",
     "Hola, me interesa la chaqueta acolchada azul. Normalmente uso una M, pero he leído que la talla es pequeña. "
     "¿Me recomiendan pedir una L? Y si no me sirve, ¿el cambio es gratuito?\n\nGracias, Ana"),
    ("correo_07_proveedor_precios.txt", "Comercial Envases del Sur <ventas@example.net>", "2026-11-25 13:02",
     "Actualización de tarifas 2027",
     "Estimados clientes:\n\nLes informamos de que a partir del 1 de enero de 2027 las cajas de cartón de tamaño "
     "mediano pasarán de 0,42 € a 0,46 € por unidad. Los pedidos confirmados antes del 15 de diciembre mantendrán "
     "el precio actual. Quedamos a su disposición.\n\nDepartamento Comercial"),
    ("correo_08_cambio_direccion.txt", "Raúl Prieto <raul.prieto@example.com>", "2026-11-25 18:44",
     "Cambiar dirección de entrega",
     "Acabo de hacer el pedido 10503 y me he equivocado de dirección: puse la de mi antiguo piso. "
     "La correcta es avenida Ficticia 8, 3.º B, Córdoba. El pedido aún no ha salido, ¿pueden cambiarla hoy?\n\nRaúl"),
    ("correo_09_resena_negativa.txt", "Sofía Navarro <sofia.navarro@example.org>", "2026-11-26 09:15",
     "Muy decepcionada",
     "La lámpara llegó con el cristal rajado y el embalaje era una bolsa sin protección. Es la segunda vez que me "
     "pasa. Quiero el reembolso, no otra lámpara. Si no me responden esta semana dejaré una reseña en todas partes.\n\nSofía Navarro"),
    ("correo_10_boletin.txt", "Boletín Comercio Local <noticias@example.net>", "2026-11-26 10:00",
     "Jornada gratuita sobre comercio electrónico",
     "La asociación de comercio local organiza el 12 de diciembre una jornada gratuita sobre logística y devoluciones "
     "en tiendas online. Plazas limitadas; inscripción en la web de la asociación.\n\nUn saludo"),
]

NOTA_REUNION = """Nota de la reunion del lunes

asistentes: Pilar (direccion), Jorge (almacen), Elena (atencion al cliente)

- los pedidos se retrasan por que el almacen esta saturado desde el black friday
- hay que contestar los correos de reclamaciones en menos de 24 horas, ahora tardamos casi tres dias
- jorge dice que necesita dos personas mas hasta navidad
- elena propone una respuesta tipo para los retrasos, pero que sea personalizada
- pilar quiere un resumen semanal de las quejas con su urgencia
- proxima reunion el lunes a las 9:30
"""

LEEME = """CARPETA DE EJEMPLO · ASISTENTE DE CARPETA (IA LOCAL)

Todo lo que hay aquí es FICTICIO: personas, direcciones (example.com/.org/.net), pedidos e importes.
Sirve para practicar sin riesgo. Puedes borrar esta carpeta cuando termines.

Qué contiene
  correo_01 … correo_10 (.txt) y correo_11 (.eml)  -> 11 correos de clientes y proveedores de una tienda online
  nota_reunion.txt                                  -> notas con faltas de ortografía para el ejercicio de modificar

Qué creará el asistente (solo si lo confirmas)
  resumen_correos.csv             -> tabla con un resumen por correo (ejercicio 2)
  nota_reunion_revisada.txt       -> versión corregida de la nota (ejercicio 3)
  _copias_seguridad/              -> copia de cualquier archivo antes de sustituirlo
  _registro_asistente.txt         -> lista de todo lo que ha hecho el asistente
"""

EML = """From: Jorge Almacen <almacen@example.com>
To: atencion@example.com
Date: Wed, 26 Nov 2026 11:30:00 +0100
Subject: Rotura de stock de la chaqueta azul talla M
MIME-Version: 1.0
Content-Type: text/plain; charset="utf-8"
Content-Transfer-Encoding: 8bit

Hola, equipo:

Desde esta mañana no queda stock de la chaqueta acolchada azul en talla M. El proveedor repone el 9 de diciembre.
Hay 7 pedidos pendientes con esa talla. Hay que avisar hoy a esos clientes y ofrecerles esperar o cambiar de talla.

Jorge
"""


def crear_ejemplo():
    destino = DIR_SCRIPT / "ejercicio_correos"
    destino.mkdir(exist_ok=True)
    for nombre, de, fecha, asunto, cuerpo in CORREOS:
        texto = f"De: {de}\nPara: atencion@example.com\nFecha: {fecha}\nAsunto: {asunto}\n\n{cuerpo}\n"
        (destino / nombre).write_text(texto, encoding="utf-8")
    (destino / "correo_11_aviso_almacen.eml").write_text(EML, encoding="utf-8")
    (destino / "nota_reunion.txt").write_text(NOTA_REUNION, encoding="utf-8")
    (destino / "LEEME.txt").write_text(LEEME, encoding="utf-8")
    return destino


# --------------------------------------------------------------------------------------
# Conexión con el modelo local (API compatible con OpenAI: Ollama, LM Studio, Msty, Jan…)
# --------------------------------------------------------------------------------------
def normalizar_url(url):
    url = (url or "").strip().rstrip("/")
    if not url:
        return ""
    if not re.match(r"^https?://", url):
        url = "http://" + url
    url = url.replace("://localhost", "://127.0.0.1")
    if url.endswith("/api"):
        url = url[:-4]
    if not url.endswith("/v1"):
        url += "/v1"
    return url


def peticion(url, datos=None, timeout=20, clave=""):
    cab = {"Content-Type": "application/json"}
    if clave:
        cab["Authorization"] = "Bearer " + clave
    cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
    req = urllib.request.Request(url, data=cuerpo, headers=cab, method="POST" if cuerpo else "GET")
    with _OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def error_legible(exc, url, modelo=""):
    nombre = PROVEEDORES.get(ESTADO["proveedor"], {}).get("nombre", "el programa del modelo")
    if isinstance(exc, urllib.error.HTTPError):
        try:
            detalle = exc.read().decode("utf-8", errors="replace")
        except Exception:
            detalle = ""
        d = detalle.lower()
        if "does not support tools" in d or ("tool" in d and "support" in d):
            return (f"El modelo «{modelo}» no admite herramientas. Para el ejercicio 4 usa, por ejemplo, "
                    "qwen2.5:7b o llama3.1:8b. Los ejercicios 1, 2 y 3 funcionan con cualquier modelo.")
        if exc.code == 404 or "not found" in d:
            return (f"El modelo «{modelo}» no está disponible en {nombre}. Pulsa «Ver modelos» y elige uno de la "
                    "lista (en Ollama se descarga con: ollama pull NOMBRE).")
        if exc.code in (401, 403):
            return "El servidor del modelo ha rechazado la conexión (401/403). Revisa la clave o los permisos del servidor."
        return f"El servidor del modelo respondió con un error {exc.code}. {detalle[:300]}"
    if isinstance(exc, (socket.timeout, TimeoutError)) or "timed out" in str(exc):
        return ("El modelo tarda demasiado. Prueba con un modelo más pequeño (por ejemplo, llama3.2:3b) "
                "o con un texto más corto. La primera respuesta tras abrir el modelo suele ser la más lenta.")
    return (f"No encuentro {nombre} en {url}. Comprueba que el programa está abierto. En LM Studio, además, "
            "inicia el servidor local (pestaña Developer → Start server); en Msty, revisa el puerto en la "
            "configuración de Local AI. Detalle técnico: " + str(exc)[:160])


def ver_modelos(url, timeout=6):
    url = normalizar_url(url)
    try:
        datos = peticion(url + "/models", timeout=timeout, clave=ESTADO["clave"])
        ids = [m.get("id") for m in datos.get("data", []) if m.get("id")]
        return {"ok": True, "url": url, "modelos": sorted(ids)}
    except Exception as e1:  # Ollama antiguo: probamos su API nativa
        try:
            base = url[:-3] if url.endswith("/v1") else url
            datos = peticion(base + "/api/tags", timeout=timeout)
            ids = [m.get("name") for m in datos.get("models", []) if m.get("name")]
            return {"ok": True, "url": url, "modelos": sorted(ids)}
        except Exception:
            return {"ok": False, "url": url, "error": error_legible(e1, url)}


# Puertos en los que suelen escuchar los programas de modelos locales: (puerto, clave de proveedor).
CANDIDATOS = [(11434, "ollama"), (11435, "ollama"), (1234, "lmstudio"), (10000, "msty"), (11964, "msty"),
              (1337, "jan"), (8080, "otro"), (4891, "otro"), (5001, "otro")]


def detectar():
    """Prueba los puertos habituales de Ollama, LM Studio, Msty, Jan y otros servidores locales."""
    def probar(c):
        puerto, clave = c
        r = ver_modelos(f"http://127.0.0.1:{puerto}/v1", timeout=2)
        if not r["ok"]:
            return None
        nombre = PROVEEDORES[clave]["nombre"] if clave != "otro" else f"Otro servidor local (puerto {puerto})"
        return {"proveedor": clave, "nombre": nombre, "puerto": puerto, "url": r["url"], "modelos": r["modelos"]}
    with ThreadPoolExecutor(max_workers=len(CANDIDATOS)) as ex:
        res = [x for x in ex.map(probar, CANDIDATOS) if x]
    res.sort(key=lambda x: (not x["modelos"], CANDIDATOS.index((x["puerto"], x["proveedor"]))))  # primero los que tienen modelos
    return res


def limpiar_respuesta(texto):
    texto = re.sub(r"<think>.*?</think>", "", texto or "", flags=re.S | re.I)
    texto = re.sub(r"^.*?</think>", "", texto, flags=re.S | re.I)  # por si falta la etiqueta de apertura
    return texto.strip()


def chat(mensajes, herramientas=None, temperatura=0.2, max_tokens=1200):
    url = normalizar_url(ESTADO["url"])
    modelo = ESTADO["modelo"]
    if not modelo:
        raise ValueError("Elige primero un modelo en «Preparación».")
    datos = {"model": modelo, "messages": mensajes, "temperature": temperatura,
             "max_tokens": max_tokens, "stream": False}
    if herramientas:
        datos["tools"] = herramientas
    t0 = time.time()
    try:
        r = peticion(url + "/chat/completions", datos, timeout=420, clave=ESTADO["clave"])
    except Exception as e:
        raise ValueError(error_legible(e, url, modelo))
    msg = (r.get("choices") or [{}])[0].get("message") or {}
    llamadas = msg.get("tool_calls") or []
    contenido = limpiar_respuesta(msg.get("content") or "")
    if herramientas and not llamadas:
        llamadas = herramienta_en_texto(contenido)
        if llamadas:
            contenido = ""
    return {"contenido": contenido, "llamadas": llamadas, "segundos": round(time.time() - t0, 1),
            "tokens": (r.get("usage") or {}).get("completion_tokens")}


def herramienta_en_texto(texto):
    """Algunos modelos pequeños escriben la llamada como JSON en el texto: la reconocemos."""
    t = re.sub(r"^```(?:json)?|```$", "", texto.strip(), flags=re.M).strip()
    if not t.startswith("{"):
        return []
    try:
        obj = json.loads(t)
    except ValueError:
        return []
    nombre = obj.get("name") or obj.get("function") or obj.get("herramienta")
    args = obj.get("arguments") or obj.get("parameters") or obj.get("argumentos") or {}
    if nombre in ("listar_archivos", "leer_archivo", "escribir_archivo"):
        return [{"id": "txt_" + secrets.token_hex(4), "type": "function",
                 "function": {"name": nombre, "arguments": json.dumps(args, ensure_ascii=False)}}]
    return []


# --------------------------------------------------------------------------------------
# Ejercicios
# --------------------------------------------------------------------------------------
SISTEMA_LECTOR = ("Eres un asistente que responde en español formal y claro. Respondes SOLO con la "
                  "información que aparece en el documento. Si el documento no contiene la respuesta, "
                  "dilo expresamente. No inventes nombres, cifras ni fechas.")


def ejercicio_preguntar(nombres, pregunta):
    if not nombres:
        raise ValueError("Marca al menos un archivo.")
    if len(nombres) > 5:
        raise ValueError("Para este ejercicio, marca como máximo 5 archivos.")
    partes, recortado = [], False
    for n in nombres:
        texto, rec = para_modelo(leer_texto(n))
        recortado = recortado or rec
        partes.append(f"=== ARCHIVO: {n} ===\n{texto}")
    registrar("LEÍDO " + ", ".join(nombres) + " (ejercicio 1)")
    mensajes = [{"role": "system", "content": SISTEMA_LECTOR},
                {"role": "user", "content": "\n\n".join(partes) + f"\n\n=== PETICIÓN ===\n{pregunta.strip()}"}]
    r = chat(mensajes)
    r["recortado"] = recortado
    return r


def sistema_correo(categorias):
    return ("Eres un asistente administrativo de una tienda online. Lees UN correo y respondes SIEMPRE con "
            "exactamente cuatro líneas, sin saludo ni texto adicional:\n"
            "RESUMEN: una frase de 25 palabras como máximo, con los datos clave (pedido, importe, plazo)\n"
            f"CATEGORIA: una sola de estas: {', '.join(categorias)}\n"
            "URGENCIA: Alta, Media o Baja\n"
            "ACCION: siguiente paso recomendado, 12 palabras como máximo\n\n"
            "Regla de urgencia: Alta si hay un plazo de 48 horas o menos, un cobro indebido, un producto "
            "peligroso o la amenaza de una reclamación o una reseña negativa; Baja si es informativo o un "
            "agradecimiento; Media en el resto. Si dudas de la categoría, escribe Otro. No inventes datos.")


def interpretar_correo(texto, categorias):
    def linea(clave):
        m = re.search(rf"^\W*{clave}\W*\s*[:：]\s*\**\s*(.+)$", texto, re.M | re.I)
        return m.group(1).strip().strip("*").strip() if m else ""
    res = {"resumen": linea("resumen"), "categoria": linea("categor[ií]a"),
           "urgencia": linea("urgencia"), "accion": linea("acci[oó]n")}
    revisar = []
    cat_ok = ""
    for c in categorias:
        if sin_tildes(c) == sin_tildes(res["categoria"]) or sin_tildes(c) in sin_tildes(res["categoria"]).split():
            cat_ok = c
            break
    if not cat_ok:
        revisar.append("categoría")
        cat_ok = "Otro" if "Otro" in categorias else (categorias[-1] if categorias else "")
    res["categoria"] = cat_ok
    u = sin_tildes(res["urgencia"])
    res["urgencia"] = "Alta" if "alta" in u else "Baja" if "baja" in u else "Media" if "media" in u else ""
    if not res["urgencia"]:
        revisar.append("urgencia")
    if not res["resumen"]:
        revisar.append("resumen")
    res["revisar"] = ", ".join(revisar)
    return res


def ejercicio_correo(nombre, categorias):
    categorias = [c.strip() for c in categorias if c.strip()][:10] or ["Pedido", "Reclamación", "Factura", "Consulta", "Otro"]
    texto_original = leer_texto(nombre)
    cab = cabeceras_correo(texto_original)
    texto, _ = para_modelo(texto_original)
    r = chat([{"role": "system", "content": sistema_correo(categorias)},
              {"role": "user", "content": "CORREO:\n" + texto}], temperatura=0, max_tokens=300)
    fila = {"archivo": nombre, **cab, **interpretar_correo(r["contenido"], categorias)}
    if fila["revisar"]:
        # Segundo intento, más estricto, solo si la respuesta no tenía el formato pedido.
        r2 = chat([{"role": "system", "content": sistema_correo(categorias)},
                   {"role": "user", "content": "CORREO:\n" + texto},
                   {"role": "assistant", "content": r["contenido"]},
                   {"role": "user", "content": "Tu respuesta no tiene el formato pedido. Repite SOLO las cuatro "
                    "líneas RESUMEN:, CATEGORIA:, URGENCIA: y ACCION:."}], temperatura=0, max_tokens=300)
        fila2 = {"archivo": nombre, **cab, **interpretar_correo(r2["contenido"], categorias)}
        if len(fila2["revisar"]) < len(fila["revisar"]) or not fila2["revisar"]:
            fila, r = fila2, r2
    fila["respuesta_bruta"] = r["contenido"]
    fila["segundos"] = r["segundos"]
    registrar(f"LEÍDO {nombre} (ejercicio 2, resumen de correo)")
    return fila


def csv_correos(filas, separador=";"):
    cols = ["archivo", "fecha", "remitente", "asunto", "resumen", "categoria", "urgencia", "accion_sugerida", "revisar"]
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=separador, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    w.writerow(cols)
    for f in filas:
        w.writerow([f.get("archivo", ""), f.get("fecha", ""), f.get("remitente", ""), f.get("asunto", ""),
                    f.get("resumen", ""), f.get("categoria", ""), f.get("urgencia", ""),
                    f.get("accion", f.get("accion_sugerida", "")), f.get("revisar", "")])
    return buf.getvalue()


SISTEMA_EDITOR = ("Eres un editor de textos en español. Aplicas EXACTAMENTE la instrucción del usuario al "
                  "texto y devuelves SOLO el texto final completo: sin comentarios, sin explicar los cambios, "
                  "sin comillas y sin bloques de código. Conserva todos los datos (nombres, cifras, fechas) "
                  "salvo que la instrucción pida otra cosa.")


def ejercicio_modificar(nombre, instruccion):
    original = leer_texto(nombre)
    if len(original) > MAX_CHARS_MODELO:
        raise ValueError("El archivo es demasiado largo para este ejercicio (máximo unos 8.000 caracteres).")
    r = chat([{"role": "system", "content": SISTEMA_EDITOR},
              {"role": "user", "content": f"INSTRUCCIÓN: {instruccion.strip()}\n\nTEXTO:\n{original}"}],
             temperatura=0.2, max_tokens=2500)
    nuevo = re.sub(r"^```[a-zA-Z]*\n|\n```\s*$", "", r["contenido"].strip())
    registrar(f"LEÍDO {nombre} (ejercicio 3, propuesta de cambios; todavía no se ha guardado nada)")
    base, ext = os.path.splitext(nombre)
    ext_salida = ext if ext.lower() in EXT_ESCRITURA else ".txt"
    return {"original": original, "nuevo": nuevo, "diferencias": diferencias(original, nuevo),
            "sugerido": f"{base}_revisado{ext_salida}", "segundos": r["segundos"],
            "se_puede_sustituir": ext.lower() in EXT_ESCRITURA}


def diferencias(a, b):
    tok = lambda s: re.findall(r"\s+|[\wÀ-ÿ]+|[^\w\s]", s)
    ta, tb = tok(a), tok(b)
    sm = difflib.SequenceMatcher(a=ta, b=tb, autojunk=False)
    salida, cambios = [], 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            salida.append(["=", "".join(ta[i1:i2])])
        else:
            cambios += 1
            if i2 > i1:
                salida.append(["-", "".join(ta[i1:i2])])
            if j2 > j1:
                salida.append(["+", "".join(tb[j1:j2])])
    return {"segmentos": salida, "cambios": cambios, "parecido": round(sm.ratio() * 100)}


HERRAMIENTAS = [
    {"type": "function", "function": {
        "name": "listar_archivos",
        "description": "Devuelve la lista de archivos de la carpeta de trabajo del usuario.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "leer_archivo",
        "description": "Lee el contenido de un archivo de texto de la carpeta de trabajo.",
        "parameters": {"type": "object", "properties": {
            "nombre": {"type": "string", "description": "Nombre exacto del archivo, por ejemplo correo_01.txt"}},
            "required": ["nombre"]}}},
    {"type": "function", "function": {
        "name": "escribir_archivo",
        "description": ("Crea o sustituye un archivo de texto (.txt, .md, .csv, .json o .html) en la carpeta "
                        "de trabajo. El usuario tendrá que confirmarlo antes de que se guarde."),
        "parameters": {"type": "object", "properties": {
            "nombre": {"type": "string", "description": "Nombre del archivo, sin carpetas"},
            "contenido": {"type": "string", "description": "Texto completo del archivo"}},
            "required": ["nombre", "contenido"]}}},
]


def sistema_libre():
    lista = "\n".join(f"- {a['nombre']} ({a['bytes']} bytes)" for a in listar_archivos()) or "(vacía)"
    return ("Eres un asistente de oficina que trabaja sobre UNA carpeta del usuario, en español formal. "
            "Dispones de tres herramientas: listar_archivos, leer_archivo y escribir_archivo. "
            "Reglas: 1) Nunca inventes el contenido de un archivo: léelo antes con leer_archivo. "
            "2) Para crear o cambiar un archivo usa escribir_archivo; el usuario lo confirmará. "
            "3) No puedes borrar archivos ni salir de la carpeta. 4) Cuando termines, explica en pocas frases "
            "qué has hecho y qué archivos has leído o propuesto escribir.\n\n"
            f"Archivos que hay ahora en la carpeta:\n{lista}")


def ejecutar_herramienta(nombre, args):
    if nombre == "listar_archivos":
        return json.dumps([{"nombre": a["nombre"], "bytes": a["bytes"]} for a in listar_archivos()], ensure_ascii=False)
    if nombre == "leer_archivo":
        n = args.get("nombre", "")
        texto, rec = para_modelo(leer_texto(n))
        registrar(f"LEÍDO {n} (ejercicio 4, a petición del modelo)")
        return texto
    raise ValueError("Herramienta desconocida: " + str(nombre))


# --------------------------------------------------------------------------------------
# Servidor web local
# --------------------------------------------------------------------------------------
class Manejador(BaseHTTPRequestHandler):
    server_version = "AsistenteCarpeta/" + VERSION

    def log_message(self, fmt, *args):  # silencio en la ventana negra
        pass

    def _host_valido(self):
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        return host in ("127.0.0.1", "localhost")

    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        if not self._host_valido():
            return self._enviar(403, {"error": "Acceso no permitido."})
        if self.path in ("/", "/index.html"):
            html = PAGINA.replace("__TOKEN__", TOKEN).replace("__VERSION__", VERSION)
            return self._enviar(200, html.encode("utf-8"), "text/html; charset=utf-8")
        if self.path == "/favicon.ico":
            return self._enviar(204, b"", "image/x-icon")
        return self._enviar(404, {"error": "No encontrado."})

    def do_POST(self):
        if not self._host_valido() or self.headers.get("X-Token") != TOKEN:
            return self._enviar(403, {"error": "Acceso no permitido. Recarga la página del asistente."})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            datos = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
        except ValueError:
            return self._enviar(400, {"error": "Petición no válida."})
        try:
            respuesta = self.rutas(self.path, datos)
            self._enviar(200, respuesta)
        except ValueError as e:
            self._enviar(200, {"error": str(e)})
        except Exception as e:  # nunca dejamos la página sin respuesta
            self._enviar(200, {"error": "Error inesperado: " + str(e)[:300]})

    def rutas(self, ruta, d):
        if ruta == "/api/estado":
            return {"carpeta": str(ESTADO["carpeta"] or ""), "proveedor": ESTADO["proveedor"],
                    "url": ESTADO["url"], "modelo": ESTADO["modelo"], "proveedores": PROVEEDORES,
                    "archivos": listar_archivos(), "version": VERSION, "python": sys.version.split()[0],
                    "dir_script": str(DIR_SCRIPT), "ext_lectura": sorted(EXT_LECTURA)}
        if ruta == "/api/detectar":
            return {"encontrados": detectar()}
        if ruta == "/api/modelos":
            return ver_modelos(d.get("url", ""))
        if ruta == "/api/configurar":
            prov = d.get("proveedor", ESTADO["proveedor"])
            ESTADO["proveedor"] = prov if prov in PROVEEDORES else "otro"
            ESTADO["url"] = normalizar_url(d.get("url") or PROVEEDORES[ESTADO["proveedor"]]["url"])
            ESTADO["modelo"] = str(d.get("modelo", "")).strip()
            ESTADO["clave"] = str(d.get("clave", "")).strip()
            guardar_config()
            return {"ok": True, "url": ESTADO["url"], "modelo": ESTADO["modelo"]}
        if ruta == "/api/probar":
            r = chat([{"role": "user", "content": "Responde únicamente con la palabra: FUNCIONA"}],
                     temperatura=0, max_tokens=20)
            return {"ok": True, "respuesta": r["contenido"][:200], "segundos": r["segundos"]}
        if ruta == "/api/carpeta":
            ok, msg = validar_carpeta(d.get("ruta", ""))
            if not ok:
                raise ValueError(msg)
            ESTADO["carpeta"] = Path(msg)
            guardar_config()
            registrar(f"CARPETA elegida: {msg} (asistente {VERSION})")
            return {"ok": True, "carpeta": msg, "archivos": listar_archivos()}
        if ruta == "/api/carpeta/dialogo":
            p, err = elegir_carpeta_dialogo()
            if err:
                raise ValueError(err)
            if not p:
                return {"cancelado": True}
            return self.rutas("/api/carpeta", {"ruta": p})
        if ruta == "/api/carpeta/ejemplo":
            destino = crear_ejemplo()
            return self.rutas("/api/carpeta", {"ruta": str(destino)})
        if ruta == "/api/abrir":
            return abrir_carpeta_sistema(d.get("sub", ""))
        if ruta == "/api/archivos":
            return {"archivos": listar_archivos()}
        if ruta == "/api/leer":
            texto = leer_texto(d.get("nombre", ""))
            return {"texto": texto[:60_000], "recortado": len(texto) > 60_000}
        if ruta == "/api/ej/preguntar":
            return ejercicio_preguntar(d.get("nombres") or [], d.get("pregunta", ""))
        if ruta == "/api/ej/correo":
            return ejercicio_correo(d.get("nombre", ""), d.get("categorias") or [])
        if ruta == "/api/ej/csv":
            return {"csv": csv_correos(d.get("filas") or [], d.get("separador") or ";")}
        if ruta == "/api/ej/modificar":
            return ejercicio_modificar(d.get("nombre", ""), d.get("instruccion", ""))
        if ruta == "/api/escribir":
            if d.get("confirmado") is not True:
                raise ValueError("Falta la confirmación del usuario.")
            return escribir(d.get("nombre", ""), str(d.get("contenido", "")), d.get("motivo", ""))
        if ruta == "/api/existe":
            r = ruta_segura(d.get("nombre", ""), para_escribir=True)
            return {"existe": r.exists()}
        if ruta == "/api/libre":
            mensajes = d.get("mensajes") or []
            if not mensajes or mensajes[0].get("role") != "system":
                mensajes = [{"role": "system", "content": sistema_libre()}] + mensajes
            return chat(mensajes, herramientas=HERRAMIENTAS, temperatura=0.1, max_tokens=2000)
        if ruta == "/api/herramienta":
            try:
                args = d.get("argumentos")
                if isinstance(args, str):
                    args = json.loads(args or "{}")
                return {"resultado": ejecutar_herramienta(d.get("nombre"), args or {})}
            except ValueError as e:
                return {"resultado": "ERROR: " + str(e)}
        if ruta == "/api/registro":
            c = ESTADO["carpeta"]
            p = c / "_registro_asistente.txt" if c else None
            return {"texto": p.read_text(encoding="utf-8")[-20000:] if p and p.exists() else ""}
        raise ValueError("Ruta desconocida.")


# --------------------------------------------------------------------------------------
# Página (se sirve en http://127.0.0.1:PUERTO)
# --------------------------------------------------------------------------------------
PAGINA = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Asistente de carpeta · IA local</title>
<style>
:root{--red:#FF2E00;--ink:#111;--paper:#f4f4f4;--white:#fff;--g100:#f4f4f4;--g200:#e5e5e5;--g300:#d4d4d4;--g500:#6b6b6b;--g700:#404040;
--ok:#1e7a46;--warn:#b45309;--sans:"Helvetica Neue",Helvetica,Arial,"Segoe UI",system-ui,sans-serif;--mono:"Cascadia Mono",Consolas,Menlo,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 var(--sans)}
button,input,select,textarea{font:inherit;color:inherit}button{cursor:pointer}
:focus-visible{outline:3px solid #2b6cff;outline-offset:2px}
header{background:#fff;border-bottom:1px solid var(--ink);display:flex;align-items:stretch;flex-wrap:wrap;position:sticky;top:0;z-index:5}
.brand{display:flex;gap:12px;align-items:center;padding:12px 20px;border-right:1px solid var(--ink)}
.logo{width:30px;height:30px;background:var(--red);color:#fff;display:grid;place-items:center;font-weight:900}
.brand small{display:block;font:900 10px var(--mono);letter-spacing:.14em;color:var(--g500);text-transform:uppercase}
.brand b{font:900 19px var(--sans);text-transform:uppercase}
.est{display:flex;flex-wrap:wrap;flex:1}
.est div{padding:10px 18px;border-right:1px solid var(--g300);font-size:14px;display:flex;gap:8px;align-items:center;min-width:0}
.est div span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:46vw}
.dot{width:12px;height:12px;border-radius:50%;background:var(--g300);flex:none}.dot.ok{background:var(--ok)}.dot.no{background:var(--red)}
.wrap{display:grid;grid-template-columns:250px minmax(0,1fr);max-width:1400px;margin:0 auto;background:#fff;border-left:1px solid var(--ink);border-right:1px solid var(--ink);min-height:calc(100vh - 58px)}
nav{border-right:1px solid var(--ink);padding:14px 0}
nav button{display:block;width:100%;text-align:left;border:0;background:none;padding:12px 18px;border-left:5px solid transparent;font-weight:700}
nav button small{display:block;font:700 11px var(--mono);color:var(--g500);letter-spacing:.06em;text-transform:uppercase}
nav button:hover{background:var(--g100)}nav button.on{border-left-color:var(--red);background:var(--g100)}
nav button[disabled]{opacity:.45;cursor:not-allowed}
main{padding:26px 34px 60px;min-width:0}
h1{font:900 28px/1.1 var(--sans);text-transform:uppercase;margin:0 0 6px;letter-spacing:-.01em}
.kk{font:900 11px var(--mono);letter-spacing:.14em;color:var(--red);text-transform:uppercase}
h2{font:900 17px var(--sans);text-transform:uppercase;margin:26px 0 8px}
.lead{color:var(--g700);max-width:70ch}
.box{border:1px solid var(--ink);padding:16px 18px;margin:14px 0;background:#fff;position:relative}
.box.paso::before{content:"";position:absolute;left:-1px;top:-1px;bottom:-1px;width:6px;background:var(--red)}
.box h3{margin:0 0 6px;font:900 16px var(--sans);text-transform:uppercase}
.note{border-left:5px solid var(--red);background:rgba(255,46,0,.07);padding:12px 14px;margin:12px 0;font-size:15px}
.note.ok{border-color:var(--ok);background:rgba(30,122,70,.09)}.note.warn{border-color:var(--warn);background:rgba(180,83,9,.09)}
.btn{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--ink);background:#fff;padding:10px 16px;font:700 12px var(--mono);text-transform:uppercase;letter-spacing:.07em;min-height:42px}
.btn:hover{background:var(--ink);color:#fff}.btn.red{background:var(--red);border-color:var(--red);color:#fff}.btn.red:hover{background:var(--ink);border-color:var(--ink)}
.btn.dark{background:var(--ink);color:#fff}.btn[disabled]{opacity:.5;cursor:wait}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
label.l{display:block;font:900 11px var(--mono);letter-spacing:.1em;text-transform:uppercase;margin:12px 0 5px}
input[type=text],select,textarea{width:100%;border:1px solid var(--ink);padding:10px 12px;background:#fff}
textarea{min-height:90px;resize:vertical}
.files{border:1px solid var(--ink);max-height:320px;overflow:auto}
.files label{display:flex;gap:10px;align-items:center;padding:8px 12px;border-bottom:1px solid var(--g200);font-size:15px}
.files label:hover{background:var(--g100)}.files em{margin-left:auto;font:12px var(--mono);color:var(--g500);font-style:normal}
.out{white-space:pre-wrap;background:var(--g100);border:1px solid var(--g300);padding:14px;font-size:15px;max-height:420px;overflow:auto}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid var(--g300);padding:7px 9px;text-align:left;vertical-align:top}
th{background:var(--ink);color:#fff;font:700 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;position:sticky;top:0}
.tw{max-height:460px;overflow:auto;border:1px solid var(--ink)}
.u-Alta{color:#fff;background:var(--red);font-weight:700}.u-Media{background:#fde7c2}.u-Baja{background:#dff1e6}
.rev{color:var(--warn);font-weight:700}
.diff{white-space:pre-wrap;border:1px solid var(--ink);padding:14px;max-height:460px;overflow:auto;background:#fff;font-size:16px;line-height:1.75}
.diff ins,.chip-add{background:#c6ff00;color:#111;text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:3px;padding:1px 2px;border-radius:2px;box-shadow:0 0 0 1px #8bb000}
.diff del,.chip-del{background:#ff9bd2;color:#111;text-decoration:line-through;text-decoration-thickness:2px;padding:1px 2px;border-radius:2px;box-shadow:0 0 0 1px #c2549a}
.diff ins::before,.chip-add::before{content:"＋";font:900 .7em var(--mono);vertical-align:super;margin-right:2px}
.diff del::before,.chip-del::before{content:"－";font:900 .7em var(--mono);vertical-align:super;margin-right:2px}
.vistas{display:flex;gap:0;margin:10px 0 0;flex-wrap:wrap}
.vistas button{border:1px solid var(--ink);background:#fff;padding:8px 14px;font:700 12px var(--mono);text-transform:uppercase;letter-spacing:.06em;margin-right:-1px}
.vistas button[aria-pressed=true]{background:var(--ink);color:#fff}
.ojo{border:1px solid var(--ink);background:#fff;padding:3px 9px;font:700 11px var(--mono);text-transform:uppercase;letter-spacing:.05em;min-height:30px;display:inline-flex;align-items:center;gap:6px;flex:none}
.ojo:hover{background:var(--ink);color:#fff}.ojo[disabled]{opacity:.35;cursor:not-allowed}
.ojo svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2}
.files label{gap:10px}.files .nom{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis}
.files .fila{display:flex;gap:10px;align-items:center;padding:8px 12px;border-bottom:1px solid var(--g200);font-size:15px}.files .fila em{margin-left:auto}
#viewer{max-width:860px}#viewer pre{margin:0;white-space:pre-wrap;word-break:break-word;font:14.5px/1.6 var(--mono);background:var(--g100);border:1px solid var(--g300);padding:14px;max-height:62vh;overflow:auto}
.cambios{border-collapse:collapse;width:100%;font-size:15px;margin-top:8px}.cambios th,.cambios td{border:1px solid var(--g300);padding:6px 9px;text-align:left}
.cambios th{background:var(--ink);color:#fff;font:700 11px var(--mono);text-transform:uppercase}
.ayuda{border:1px solid var(--g300);background:var(--g100);padding:0 14px;margin:10px 0}.ayuda summary{cursor:pointer;padding:11px 0;font-weight:700}
.ayuda p,.ayuda ul{margin:0 0 10px}.ayuda ul{padding-left:20px}.ayuda li{margin:4px 0}
.enc{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.btn.pend{border-style:dashed;opacity:.75}.btn.pend::after{content:" · falta probar conexión";font-weight:400;text-transform:none;letter-spacing:0}
.cn{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.chat{border:1px solid var(--ink);max-height:480px;overflow:auto;padding:12px;background:var(--g100)}
.msg{margin:8px 0;padding:10px 12px;border:1px solid var(--g300);background:#fff;white-space:pre-wrap}
.msg.u{border-left:5px solid var(--ink)}.msg.a{border-left:5px solid var(--red)}.msg.t{font:13px var(--mono);color:var(--g700);background:#fafafa}
.confirm{border:2px solid var(--red);background:#fff5f2;padding:14px;margin:10px 0}
.spin{display:inline-block;width:14px;height:14px;border:3px solid var(--g300);border-top-color:var(--red);border-radius:50%;animation:g 1s linear infinite;vertical-align:-2px}
@keyframes g{to{transform:rotate(360deg)}}
.prog{height:10px;border:1px solid var(--ink);margin:10px 0}.prog i{display:block;height:100%;background:var(--red);width:0;transition:width .3s}
dialog{border:2px solid var(--ink);padding:0;max-width:620px;width:calc(100% - 32px)}
dialog::backdrop{background:rgba(0,0,0,.6)}
dialog .dh{background:var(--ink);color:#fff;padding:12px 16px;font:900 15px var(--sans);text-transform:uppercase}
dialog .db{padding:16px}dialog .df{padding:12px 16px;border-top:1px solid var(--g300);display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap}
.hint{font-size:14px;color:var(--g500)}
.barra{background:#fff;border-bottom:1px solid var(--ink);padding:8px 20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.barra .l2{font:900 10px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--red)}
.barra code{flex:1;min-width:200px;word-break:break-all;font-size:13px}
.btn.sm{padding:6px 12px;min-height:34px;font-size:11px}
code{font-family:var(--mono);background:var(--g100);border:1px solid var(--g200);padding:1px 5px;font-size:.9em}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:860px){.wrap{grid-template-columns:1fr}nav{display:flex;overflow:auto;border-right:0;border-bottom:1px solid var(--ink);padding:0}
nav button{white-space:nowrap;border-left:0;border-bottom:5px solid transparent;width:auto}nav button.on{border-bottom-color:var(--red)}main{padding:18px 16px 50px}.grid2{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style></head><body>
<header>
  <div class="brand"><div class="logo">R</div><div><small>Ejercicios · IA local</small><b>Asistente de carpeta</b></div></div>
  <div class="est">
    <div title="Modelo"><i class="dot" id="d-mod"></i><span id="s-mod">Modelo: sin elegir</span></div>
    <div title="Carpeta"><i class="dot" id="d-car"></i><span id="s-car">Carpeta: sin elegir</span></div>
  </div>
</header>
<div class="barra" id="barra" hidden><span class="l2">Carpeta de trabajo</span><code id="b-ruta-txt"></code>
  <button class="btn sm" id="b-abrir" type="button">Abrir carpeta</button><button class="btn sm" id="b-copiar" type="button">Copiar ruta</button></div>
<div class="wrap">
<nav aria-label="Ejercicios">
  <button type="button" data-v="prep" class="on"><small>Paso 0</small>Preparación</button>
  <button type="button" data-v="e1"><small>Ejercicio 1 · solo lectura</small>Leer y preguntar</button>
  <button type="button" data-v="e2"><small>Ejercicio 2</small>Correos → CSV</button>
  <button type="button" data-v="e3"><small>Ejercicio 3</small>Modificar con confirmación</button>
  <button type="button" data-v="e4"><small>Ejercicio 4 · avanzado</small>Asistente libre</button>
  <button type="button" data-v="reg"><small>Transparencia</small>Registro de acciones</button>
</nav>
<main id="main">

<section data-p="prep">
  <div class="kk">Paso 0 · Preparación</div><h1>Conecta el modelo y elige la carpeta</h1>
  <p class="lead">Dos comprobaciones y podrá empezar. Cuando ambas luces de arriba estén en <b style="color:var(--ok)">verde</b>, pasa al ejercicio 1.</p>

  <div class="box paso"><h3>1 · ¿Con qué programa ejecutas el modelo?</h3>
    <p>Pulsa <b>Detectar servidores locales</b>: el asistente prueba los puertos habituales de Ollama, LM Studio, Msty, Jan y otros, y rellena <b>programa, dirección y modelos</b> por ti. Lo normal es no tener que escribir nada.</p>
    <div class="row"><button class="btn red" id="b-detect" type="button">Detectar servidores locales</button><span id="detect-msg" class="hint"></span></div>
    <div class="enc" id="enc"></div>
    <div class="grid2">
      <div><label class="l" for="prov">Programa</label><select id="prov"></select></div>
      <div><label class="l" for="url">Dirección del servidor (se rellena sola)</label><input type="text" id="url" spellcheck="false"></div>
    </div>
    <div class="grid2">
      <div><label class="l" for="mod">Modelo</label><select id="mod"><option value="">— pulsa «Ver modelos» —</option></select></div>
      <div><label class="l">&nbsp;</label><div class="row"><button class="btn" id="b-models" type="button">Ver modelos</button><button class="btn dark" id="b-test" type="button">Probar conexión</button></div></div>
    </div>
    <div id="test-msg"></div>
    <details class="ayuda"><summary>¿Qué significa la dirección del servidor y cuándo hay que cambiarla?</summary>
      <p>Es la «dirección postal» del programa que ejecuta el modelo. Por ejemplo, <code>http://127.0.0.1:11435/v1</code> tiene tres partes:</p>
      <ul><li><code>127.0.0.1</code> significa «este mismo ordenador»: la conversación no sale a internet.</li>
        <li><code>11435</code> es el número de «puerta» (puerto) por la que escucha el programa. Ollama usa normalmente el <b>11434</b>; algunas instalaciones usan el <b>11435</b>, y el resto de programas usan otros números.</li>
        <li><code>/v1</code> es la parte que habla el «idioma estándar» que entienden casi todos los programas. La añade el asistente solo.</li></ul>
      <p><b>¿Se detecta sola?</b> Sí: al pulsar <em>Detectar servidores locales</em> se prueban estos puertos: 11434 y 11435 (Ollama), 1234 (LM Studio), 10000 y 11964 (Msty), 1337 (Jan), y 8080, 4891 y 5001 (otros servidores). Si encuentra alguno, rellena el programa, la dirección y los modelos.</p>
      <p><b>¿Cuándo cambiarla a mano?</b> Casi nunca. Solo si <em>Detectar</em> no encuentra nada aunque el programa esté abierto y sepas que usa otro puerto, o si has cambiado el puerto en su configuración. En ese caso escribe la dirección y pulsa <em>Ver modelos</em>.</p>
      <p><b>Comprobación sin tecnicismos:</b> pega en el navegador la dirección con <code>/models</code> al final (por ejemplo, <code>http://127.0.0.1:11435/v1/models</code>). Si ves texto con los nombres de los modelos, el servidor funciona; si da error de conexión, el programa no está abierto o es otro puerto. <a id="a-probar" href="#" target="_blank" rel="noopener noreferrer">Abrir esa comprobación</a></p>
    </details>
    <details class="ayuda"><summary>«No conecta»: qué revisar según el programa</summary>
      <ul><li><b>Ollama:</b> debe estar abierto (en Windows, su icono aparece junto al reloj). Comprueba que <code>ollama list</code> muestra modelos. Si lo arrancaste con otro puerto, usa <em>Detectar</em>.</li>
        <li><b>LM Studio:</b> descarga y carga un modelo, abre la pestaña <em>Developer</em> y pulsa <em>Start server</em>; debe poner <em>Running</em> (puerto 1234).</li>
        <li><b>Msty:</b> activa <em>Local AI</em> en su configuración y deja un modelo descargado.</li>
        <li><b>Jan:</b> en <em>Settings → Local API Server</em>, pulsa <em>Start</em> (puerto 1337).</li>
        <li><b>Antivirus, cortafuegos o VPN:</b> a veces bloquean conexiones locales; prueba a pausarlos un momento. Este asistente ignora los proxies al hablar con el modelo.</li>
        <li><b>Detectar encuentra el programa pero «Probar conexión» falla:</b> casi siempre es que el modelo elegido no está descargado o el equipo no tiene memoria suficiente; prueba con <code>llama3.2:3b</code>.</li></ul>
    </details>
    <p class="hint">Recomendado para clase: <code>qwen2.5:7b</code> (8 GB de RAM o más) o <code>llama3.2:3b</code> (equipos modestos). En Ollama se descargan con <code>ollama pull qwen2.5:7b</code>.</p>
  </div>

  <div class="box paso"><h3>2 · ¿Sobre qué carpeta trabajamos?</h3>
    <p>Para practicar, usa la <b>carpeta de ejemplo</b>: contiene 11 correos ficticios y una nota con faltas. Se crea junto a este programa, en <code id="dir-script"></code>.</p>
    <div class="row"><button class="btn red" id="b-ejemplo" type="button">Crear y usar la carpeta de ejemplo</button>
      <button class="btn" id="b-dialogo" type="button">Elegir otra carpeta…</button></div>
    <label class="l" for="ruta">O escribe (pega) la ruta de la carpeta</label>
    <div class="row"><input type="text" id="ruta" placeholder="C:\Users\...\Ejercicio_IA" style="flex:1;min-width:240px"><button class="btn" id="b-ruta" type="button">Usar esta carpeta</button></div>
    <div id="car-msg"></div>
    <div id="box-files" hidden><label class="l">Archivos de la carpeta (pulsa «Ver» para leer cualquiera)</label><div class="files" id="prep-files"></div></div>
  </div>

  <div class="note warn"><b>Antes de usar tus propios archivos:</b> trabaja siempre sobre <b>copias</b>, en una carpeta creada solo para el ejercicio. No uses carpetas con datos personales de terceros sin autorización. El asistente nunca borra y pide confirmación antes de guardar, pero un modelo pequeño puede equivocarse: revisa siempre el resultado.</div>
</section>

<section data-p="e1" hidden>
  <div class="kk">Ejercicio 1 · Solo lectura</div><h1>Leer archivos y preguntar</h1>
  <p class="lead">El modelo lee los archivos que marques y responde. <b>No se modifica nada.</b> Objetivo: comprobar que el modelo responde con lo que dice el texto y detectar cuándo inventa.</p>
  <label class="l">1 · Marca de 1 a 5 archivos</label><div class="files" id="e1-files"></div>
  <label class="l" for="e1-q">2 · Qué quieres saber</label>
  <div class="row" id="e1-presets"></div>
  <textarea id="e1-q">Resume este correo en tres frases: quién escribe, qué pide y qué plazo menciona.</textarea>
  <div class="row" style="margin-top:10px"><button class="btn red" id="e1-go" type="button">Preguntar al modelo</button><span id="e1-st" class="hint"></span></div>
  <div id="e1-out"></div>
</section>

<section data-p="e2" hidden>
  <div class="kk">Ejercicio 2</div><h1>Resumir correos y volcarlos en un CSV</h1>
  <p class="lead">El asistente lee <b>cada correo por separado</b>, pide al modelo un resumen, una categoría, una urgencia y una acción, y prepara una tabla. Remitente, fecha y asunto <b>no los decide el modelo</b>: se copian de las cabeceras del correo. El CSV solo se guarda si lo confirmas.</p>
  <label class="l">1 · Correos que se van a resumir</label><div class="files" id="e2-files"></div>
  <div class="row" style="margin-top:6px"><button class="btn" type="button" id="e2-all">Marcar todos</button><button class="btn" type="button" id="e2-none">Desmarcar</button></div>
  <label class="l" for="e2-cat">2 · Categorías permitidas (separadas por comas)</label>
  <input type="text" id="e2-cat" value="Pedido, Reclamación, Factura, Consulta, Proveedor, Otro">
  <div class="row" style="margin-top:12px"><button class="btn red" id="e2-go" type="button">Resumir correos</button><button class="btn" id="e2-stop" type="button" hidden>Detener</button><span id="e2-st" class="hint"></span></div>
  <div class="prog" id="e2-prog" hidden><i></i></div>
  <div id="e2-out"></div>
</section>

<section data-p="e3" hidden>
  <div class="kk">Ejercicio 3</div><h1>Modificar un archivo, con confirmación</h1>
  <p class="lead">Antes de corregir, pulsa <b>Ver</b> para leer el archivo original. El modelo <b>propone</b> una versión nueva y tú ves los cambios marcados: <span class="chip-add">verde fluorescente y subrayado = se añade</span> <span class="chip-del">rosa fluorescente y tachado = se quita</span>. Tú decides. Por defecto se guarda <b>como archivo nuevo</b>; el original queda intacto.</p>
  <div class="grid2">
    <div><label class="l" for="e3-file">1 · Archivo</label><div class="row"><select id="e3-file" style="flex:1;min-width:180px"></select><button class="ojo" type="button" id="e3-ver" title="Leer el archivo original">VER</button></div></div>
    <div><label class="l" for="e3-pre">2 · Instrucción</label><select id="e3-pre"></select></div>
  </div>
  <textarea id="e3-ins" style="margin-top:8px"></textarea>
  <div class="row" style="margin-top:10px"><button class="btn red" id="e3-go" type="button">Proponer cambios</button><span id="e3-st" class="hint"></span></div>
  <div id="e3-out"></div>
</section>

<section data-p="e4" hidden>
  <div class="kk">Ejercicio 4 · Avanzado</div><h1>Asistente libre (como un agente)</h1>
  <p class="lead">Escribe una petición abierta. El modelo decide qué archivos <b>listar</b> o <b>leer</b> (lo hace solo y queda anotado) y, si quiere <b>escribir</b>, tú ves el contenido y confirmas o rechazas. Necesita un modelo que admita <b>herramientas</b> (por ejemplo <code>qwen2.5:7b</code> o <code>llama3.1:8b</code>); con modelos de 3B o menos el resultado es irregular.</p>
  <div class="row" id="e4-presets"></div>
  <textarea id="e4-q">Lee los correos que hablan de reclamaciones y escribe un archivo respuestas_reclamaciones.md con un borrador de respuesta cortés para cada uno.</textarea>
  <div class="row" style="margin-top:10px"><button class="btn red" id="e4-go" type="button">Enviar</button><button class="btn" id="e4-new" type="button">Nueva conversación</button><span id="e4-st" class="hint"></span></div>
  <div class="chat" id="e4-chat" style="margin-top:12px"><p class="hint" style="margin:4px">Aquí verás la conversación y cada acción del asistente.</p></div>
</section>

<section data-p="reg" hidden>
  <div class="kk">Transparencia</div><h1>Registro de acciones</h1>
  <p class="lead">Todo lo que lee o escribe el asistente queda anotado en <code>_registro_asistente.txt</code>, dentro de la carpeta. Las copias de los archivos sustituidos están en <code>_copias_seguridad</code>.</p>
  <button class="btn" id="reg-go" type="button">Actualizar</button>
  <div class="out" id="reg-out" style="margin-top:12px"></div>
</section>
</main></div>

<dialog id="viewer"><div class="dh" id="v-h"></div><div class="db"><p class="hint" id="v-m" style="margin-top:0"></p><pre id="v-t"></pre></div><div class="df"><button class="btn" type="button" id="v-cerrar">Cerrar</button></div></dialog>
<dialog id="dlg"><div class="dh" id="dlg-h"></div><div class="db" id="dlg-b"></div><div class="df" id="dlg-f"></div></dialog>

<script>
"use strict";
const TOKEN = "__TOKEN__";
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let E = {archivos: []}, filas = [], parar = false, conv = [];

async function api(ruta, datos) {
  const r = await fetch(ruta, {method: "POST", headers: {"Content-Type": "application/json", "X-Token": TOKEN}, body: JSON.stringify(datos || {})});
  const j = await r.json().catch(() => ({error: "Respuesta no válida del asistente."}));
  if (j.error) throw new Error(j.error);
  return j;
}
function aviso(el, tipo, html) { $(el).innerHTML = html ? `<div class="note ${tipo}">${html}</div>` : ""; }
function ocupado(btn, st, on, txt) {
  $(btn).disabled = on;
  if (st) $(st).innerHTML = on ? `<span class="spin"></span> ${txt || "El modelo está trabajando…"} <span class="t"></span>` : "";
  if (on && st) { const t0 = Date.now(); const el = $(st + " .t"); const iv = setInterval(() => { if (!$(btn).disabled) return clearInterval(iv); el.textContent = Math.round((Date.now() - t0) / 1000) + " s"; }, 1000); }
}
function dialogo(titulo, cuerpo, botones, valor) {
  return new Promise(res => {
    const d = $("#dlg"); $("#dlg-h").textContent = titulo; $("#dlg-b").innerHTML = cuerpo; $("#dlg-f").innerHTML = "";
    botones.forEach(([txt, val, cls]) => { const b = document.createElement("button"); b.type = "button"; b.className = "btn " + (cls || ""); b.textContent = txt;
      b.onclick = () => { const v = val && valor ? valor() : val; d.close(); res(v); }; $("#dlg-f").appendChild(b); });
    d.oncancel = () => res(null); d.showModal();
  });
}

/* ---------- estado ---------- */
async function estado() {
  E = await api("/api/estado");
  $("#dir-script").textContent = E.dir_script;
  if (!$("#prov").options.length) {
    $("#prov").innerHTML = Object.entries(E.proveedores).map(([k, p]) => `<option value="${k}">${esc(p.nombre)}</option>`).join("");
    $("#prov").value = E.proveedor; $("#url").value = E.url; actualizarComprobacion();
    if (E.modelo) $("#mod").innerHTML = `<option>${esc(E.modelo)}</option>`;
  }
  pintarEstado(); pintarArchivos();
}
let modeloOk = false;
function pintarEstado() {
  $("#d-mod").className = "dot " + (modeloOk ? "ok" : E.modelo ? "" : "no");
  $("#s-mod").textContent = E.modelo ? `Modelo: ${E.modelo}${modeloOk ? " ✓" : " (sin probar)"}` : "Modelo: sin elegir";
  $("#d-car").className = "dot " + (E.carpeta ? "ok" : "no");
  $("#s-car").textContent = E.carpeta ? "Carpeta: " + E.carpeta : "Carpeta: sin elegir";
  $("#s-car").title = E.carpeta || "";
  $("#barra").hidden = !E.carpeta; $("#b-ruta-txt").textContent = E.carpeta || "";
  if (typeof pintarPendiente === "function") pintarPendiente();
}
async function abrirCarpeta(sub) {
  try { await api("/api/abrir", {sub: sub || ""}); } catch (e) { await dialogo("No se pudo abrir", `<div class="note">${esc(e.message)}</div><p>Ruta de la carpeta:</p><div class="out">${esc(E.carpeta)}</div>`, [["Aceptar", true, "dark"]]); }
}
async function copiarRuta() {
  try { await navigator.clipboard.writeText(E.carpeta); $("#b-copiar").textContent = "¡Ruta copiada!"; }
  catch (e) { await dialogo("Copia la ruta", `<p>Selecciona el texto y pulsa Ctrl + C (Cmd + C en Mac):</p><div class="out" style="user-select:all">${esc(E.carpeta)}</div>`, [["Aceptar", true, "dark"]]); }
  setTimeout(() => { $("#b-copiar").textContent = "Copiar ruta"; }, 1800);
}
$("#b-abrir").onclick = () => abrirCarpeta();
$("#b-copiar").onclick = copiarRuta;
function kb(n) { return n < 1024 ? n + " B" : (n / 1024).toFixed(1) + " KB"; }
const OJO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M1.5 12S5.5 5 12 5s10.5 7 10.5 7-4 7-10.5 7S1.5 12 1.5 12z"/><circle cx="12" cy="12" r="3"/></svg>';
const botonVer = (a, aviso) => a.legible
  ? `<button type="button" class="ojo" data-ver="${esc(a.nombre)}" title="Leer «${esc(a.nombre)}»" aria-label="Ver el contenido de ${esc(a.nombre)}">${OJO}Ver</button>`
  : `<button type="button" class="ojo" disabled title="${esc(aviso || "Este tipo de archivo no se puede leer aquí")}" aria-label="No se puede ver ${esc(a.nombre)}">${OJO}Ver</button>`;
function pintarArchivos() {
  const leg = E.archivos.filter(a => a.legible);
  const lista = (id, filtro, marcados) => {
    const fs = leg.filter(filtro);
    $(id).innerHTML = fs.length ? fs.map(a => `<label><input type="checkbox" value="${esc(a.nombre)}"${marcados(a) ? " checked" : ""}><span class="nom">${esc(a.nombre)}</span><em>${kb(a.bytes)}</em>${botonVer(a)}</label>`).join("")
      : `<p class="hint" style="padding:10px 12px;margin:0">${E.carpeta ? "No hay archivos adecuados en la carpeta." : "Primero elige una carpeta en «Preparación»."}</p>`;
  };
  lista("#e1-files", a => true, (a) => a.nombre === (leg.find(x => x.correo) || {}).nombre);
  lista("#e2-files", a => a.correo, a => true);
  const ed = leg.filter(a => !a.nombre.startsWith("_"));
  $("#e3-file").innerHTML = ed.map(a => `<option${a.nombre === "nota_reunion.txt" ? " selected" : ""}>${esc(a.nombre)}</option>`).join("") || "<option value=''>— sin archivos —</option>";
  $("#box-files").hidden = !E.carpeta;
  $("#prep-files").innerHTML = E.archivos.length ? E.archivos.map(a => `<div class="fila"><span class="nom">${esc(a.nombre)}</span><em>${kb(a.bytes)} · ${esc(a.modificado)}</em>${botonVer(a, a.bytes > 400000 ? "Archivo demasiado grande para leerlo aquí" : "Este tipo de archivo no se puede leer aquí (solo texto, .eml y .docx)")}</div>`).join("")
    : '<p class="hint" style="padding:10px 12px;margin:0">La carpeta está vacía.</p>';
}
async function verArchivo(nombre) {
  try {
    const r = await api("/api/leer", {nombre});
    $("#v-h").textContent = nombre;
    $("#v-m").textContent = "Solo lectura: nada de lo que ves aquí se modifica." + (r.recortado ? " Se muestra el principio del archivo (es muy largo)." : "");
    $("#v-t").textContent = r.texto || "(el archivo está vacío)";
    $("#viewer").showModal(); $("#v-t").scrollTop = 0;
  } catch (e) { await dialogo("No se puede leer", `<div class="note">${esc(e.message)}</div>`, [["Aceptar", true, "dark"]]); }
}
document.addEventListener("click", e => { const b = e.target.closest("[data-ver]"); if (b) { e.preventDefault(); e.stopPropagation(); verArchivo(b.dataset.ver); } });
$("#v-cerrar").onclick = () => $("#viewer").close();
$("#e3-ver").onclick = () => { const n = $("#e3-file").value; if (n) verArchivo(n); else alert("No hay ningún archivo seleccionado."); };
async function refrescar() { const r = await api("/api/archivos"); E.archivos = r.archivos; pintarArchivos(); }

/* ---------- preparación ---------- */
$("#prov").onchange = () => { $("#url").value = E.proveedores[$("#prov").value].url; actualizarComprobacion(); $("#mod").innerHTML = '<option value="">— pulsa «Ver modelos» —</option>'; modeloOk = false; };
function aplicarServidor(f) {
  $("#prov").value = f.proveedor; $("#url").value = f.url; llenarModelos(f.modelos); actualizarComprobacion();
  aviso("#test-msg", "ok", `<b>${esc(f.nombre)} responde en ${esc(f.url)}.</b> ${f.modelos.length ? "Elige el modelo y pulsa «Probar conexión»." : "Está abierto pero no tiene modelos descargados: descarga uno (por ejemplo, <code>ollama pull qwen2.5:7b</code>) y pulsa «Ver modelos»."}`);
}
function actualizarComprobacion() { $("#a-probar").href = ($("#url").value || "").replace(/\/+$/, "") + "/models"; }
$("#url").addEventListener("input", actualizarComprobacion);
$("#b-detect").onclick = async () => {
  ocupado("#b-detect", "#detect-msg", true, "Buscando servidores locales…");
  $("#enc").innerHTML = "";
  try {
    const r = await api("/api/detectar"); ocupado("#b-detect", "#detect-msg", false);
    if (!r.encontrados.length) { $("#detect-msg").textContent = "No se ha encontrado ninguno."; aviso("#test-msg", "warn", "<b>No he encontrado ningún programa de modelos abierto.</b> Revisa tres puntos: 1) el programa está abierto (Ollama junto al reloj; LM Studio con el servidor en <em>Running</em>; Msty con <em>Local AI</em> activo); 2) tiene al menos un modelo descargado; 3) vuelve a pulsar «Detectar». Si usa un puerto poco habitual, abre «¿Qué significa la dirección…?» más abajo."); return; }
    const f = r.encontrados[0];
    $("#detect-msg").textContent = r.encontrados.length === 1 ? `Encontrado: ${f.nombre}, puerto ${f.puerto}.` : `Encontrados ${r.encontrados.length} servidores. He elegido el primero; puedes cambiar:`;
    if (r.encontrados.length > 1) { $("#enc").innerHTML = r.encontrados.map((x, i) => `<button class="btn sm" type="button" data-srv="${i}">${esc(x.nombre)} · puerto ${x.puerto} · ${x.modelos.length} modelos</button>`).join(""); $("#enc").onclick = ev => { const bt = ev.target.closest("[data-srv]"); if (bt) aplicarServidor(r.encontrados[bt.dataset.srv]); }; }
    aplicarServidor(f);
  } catch (e) { ocupado("#b-detect", "#detect-msg", false); aviso("#test-msg", "", esc(e.message)); }
};
function llenarModelos(ms) {
  modeloOk = false;
  const pref = ["qwen2.5:7b", "llama3.1:8b", "qwen2.5:3b", "llama3.2:3b", "gemma3:4b", "mistral:7b"];
  const elegido = ms.includes(E.modelo) ? E.modelo : pref.find(p => ms.includes(p)) || ms.find(m => !/embed/i.test(m)) || "";
  $("#mod").innerHTML = ms.length ? ms.map(m => `<option${m === elegido ? " selected" : ""}>${esc(m)}</option>`).join("") : '<option value="">(no hay modelos: descarga uno)</option>';
}
$("#b-models").onclick = async () => {
  try { const r = await api("/api/modelos", {url: $("#url").value}); if (!r.ok) throw new Error(r.error); $("#url").value = r.url; llenarModelos(r.modelos);
    aviso("#test-msg", "ok", `${r.modelos.length} modelos encontrados. Elige uno y pulsa «Probar conexión».`); }
  catch (e) { aviso("#test-msg", "", esc(e.message)); }
};
async function probarConexion() {
  if (!$("#mod").value) { aviso("#test-msg", "warn", "<b>Falta elegir el modelo.</b> Pulsa «Detectar servidores locales» (o «Ver modelos») y elige uno de la lista."); return false; }
  ocupado("#b-test", null, true);
  $("#test-msg").innerHTML = '<p class="hint"><span class="spin"></span> Enviando una pregunta de prueba. La primera vez el modelo tarda en cargarse (hasta 1–2 minutos)…</p>';
  let ok = false;
  try {
    await api("/api/configurar", {proveedor: $("#prov").value, url: $("#url").value, modelo: $("#mod").value});
    const r = await api("/api/probar"); modeloOk = true; ok = true; await estado();
    aviso("#test-msg", "ok", `<b>✓ Conexión correcta.</b> El modelo respondió «${esc(r.respuesta)}» en ${r.segundos} s.`);
  } catch (e) { modeloOk = false; await estado(); aviso("#test-msg", "", esc(e.message)); }
  ocupado("#b-test", null, false);
  return ok;
}
$("#b-test").onclick = probarConexion;
$("#mod").addEventListener("change", () => { modeloOk = false; pintarEstado(); });
$("#url").addEventListener("input", () => { modeloOk = false; pintarEstado(); });
async function usarCarpeta(ruta, extra) {
  try {
    const r = ruta === "ejemplo" ? await api("/api/carpeta/ejemplo") : ruta === "dialogo" ? await api("/api/carpeta/dialogo") : await api("/api/carpeta", {ruta});
    if (r.cancelado) return;
    await estado();
    aviso("#car-msg", "ok", `<b>✓ Carpeta lista.</b> Está en tu ordenador, en esta ruta:<div class="out" style="margin:8px 0;max-height:none">${esc(r.carpeta)}</div>${r.archivos.length} archivos visibles. ${extra || ""}
      <div class="row" style="margin-top:8px"><button class="btn sm dark" type="button" id="m-abrir">Abrir carpeta en el explorador</button><button class="btn sm" type="button" id="m-copiar">Copiar ruta</button></div>`);
    $("#m-abrir").onclick = () => abrirCarpeta(); $("#m-copiar").onclick = copiarRuta;
  } catch (e) { aviso("#car-msg", "", esc(e.message)); }
}
$("#b-ejemplo").onclick = () => usarCarpeta("ejemplo", "Son correos ficticios: puedes experimentar sin riesgo.");
$("#b-dialogo").onclick = () => { aviso("#car-msg", "warn", "Se ha abierto una ventana para elegir la carpeta (puede quedar detrás del navegador)."); usarCarpeta("dialogo"); };
$("#b-ruta").onclick = () => usarCarpeta($("#ruta").value);

/* ---------- navegación ---------- */
$$("nav button").forEach(b => b.onclick = () => {
  $$("nav button").forEach(x => x.classList.toggle("on", x === b));
  $$("section[data-p]").forEach(s => s.hidden = s.dataset.p !== b.dataset.v);
  if (b.dataset.v === "reg") $("#reg-go").click();
  else if (b.dataset.v !== "prep") refrescar().catch(() => {});
  window.scrollTo(0, 0);
});
function irPreparacion() { $('nav button[data-v="prep"]').click(); }
/* Devuelve true solo si la conexión con el modelo está comprobada y hay carpeta; si no, explica qué falta en una ventana. */
async function listo() {
  if (!modeloOk) {
    const hay = !!$("#mod").value;
    const r = await dialogo("Primero hay que probar la conexión",
      `<p>Los ejercicios necesitan que el modelo responda, y todavía <b>no se ha comprobado</b> la conexión.</p>
       <ol><li>Ve a <em>Preparación</em>.</li><li>Pulsa <b>Detectar servidores locales</b> y elige un modelo.</li><li>Pulsa <b>Probar conexión</b> y espera el aviso verde «✓ Conexión correcta».</li></ol>
       ${hay ? "<p>Ya hay un modelo elegido: puedo probar la conexión ahora mismo y seguir con tu ejercicio.</p>" : "<p>Todavía no hay ningún modelo elegido, así que antes hay que ir a <em>Preparación</em>.</p>"}`,
      hay ? [["Ir a Preparación", "ir"], ["Probar conexión ahora y continuar", "probar", "red"]] : [["Cancelar", null], ["Ir a Preparación", "ir", "red"]]);
    if (r === "ir") { irPreparacion(); return false; }
    if (r !== "probar") return false;
    if (!(await probarConexion())) {
      await dialogo("La conexión no se ha podido comprobar", `<p>Revisa el mensaje de <em>Preparación</em>: ahí se explica qué falla (programa cerrado, modelo no descargado…).</p>`, [["Ir a Preparación", true, "red"]]);
      irPreparacion(); return false;
    }
  }
  if (!E.carpeta) {
    const r = await dialogo("Falta elegir la carpeta", `<p>Elige la carpeta de trabajo en <em>Preparación</em>. Para practicar, pulsa <b>Crear y usar la carpeta de ejemplo</b>.</p>`, [["Cancelar", null], ["Ir a Preparación", "ir", "red"]]);
    if (r === "ir") irPreparacion();
    return false;
  }
  return true;
}
/* Estado visible de los ejercicios mientras no se haya comprobado la conexión */
function pintarPendiente() {
  ["#e1-go", "#e2-go", "#e3-go", "#e4-go"].forEach(id => { const b = $(id); b.classList.toggle("pend", !modeloOk); b.title = modeloOk ? "" : "Antes hay que probar la conexión (Preparación)"; });
  $$(".cn").forEach(x => x.hidden = modeloOk);
}
['e1', 'e2', 'e3', 'e4'].forEach(k => {
  const lead = document.querySelector(`section[data-p=${k}] .lead`);
  lead.insertAdjacentHTML("afterend", '<div class="note warn cn" role="status"><b>Pendiente:</b> la conexión con el modelo todavía no está comprobada. <button type="button" class="btn sm" data-pc>Probar conexión ahora</button></div>');
});
document.addEventListener("click", async e => { if (e.target.closest("[data-pc]")) { if (!$("#mod").value) irPreparacion(); else if (!(await probarConexion())) irPreparacion(); } });
const marcados = id => $$(id + " input:checked").map(x => x.value);

/* ---------- ejercicio 1 ---------- */
const P1 = [["Resumen", "Resume este correo en tres frases: quién escribe, qué pide y qué plazo menciona."],
  ["Datos clave", "Extrae en una lista: número de pedido, importes, fechas y plazos. Si un dato no aparece, escribe «no consta»."],
  ["Comparar", "Compara los archivos marcados: ¿qué problema se repite y cuál es el más urgente? Justifícalo citando el archivo."],
  ["Prueba de invención", "¿Cuál es el número de teléfono del cliente? (Si no aparece en el texto, dilo.)"]];
$("#e1-presets").innerHTML = P1.map((p, i) => `<button class="btn" type="button" data-i="${i}">${esc(p[0])}</button>`).join("");
$("#e1-presets").onclick = e => { const b = e.target.closest("button"); if (b) $("#e1-q").value = P1[b.dataset.i][1]; };
$("#e1-go").onclick = async () => {
  if (!(await listo())) return; const ns = marcados("#e1-files");
  ocupado("#e1-go", "#e1-st", true);
  try {
    const r = await api("/api/ej/preguntar", {nombres: ns, pregunta: $("#e1-q").value});
    $("#e1-out").innerHTML = `<h2>Respuesta del modelo</h2><div class="out">${esc(r.contenido)}</div>
      <p class="hint">${r.segundos} s · ${ns.length} archivo(s) leído(s), ninguno modificado.${r.recortado ? " Atención: algún archivo era largo y se recortó." : ""}</p>
      <div class="note"><b>Comprueba:</b> abre el archivo original y verifica cada dato. ¿Hay algo que el modelo haya añadido y no esté en el texto?</div>
      <button class="btn" type="button" id="e1-save">Guardar esta respuesta como archivo…</button>`;
    $("#e1-save").onclick = () => guardarConConfirmacion("respuesta_" + (ns[0] || "consulta").replace(/\.[^.]+$/, "") + ".txt",
      "PREGUNTA: " + $("#e1-q").value + "\nARCHIVOS: " + ns.join(", ") + "\n\nRESPUESTA DEL MODELO (" + E.modelo + "):\n" + r.contenido + "\n", "respuesta del ejercicio 1");
  } catch (e) { aviso("#e1-out", "", esc(e.message)); }
  ocupado("#e1-go", "#e1-st", false);
};

/* ---------- guardar con confirmación ---------- */
async function guardarConConfirmacion(nombre, contenido, motivo) {
  const cuerpo = `<p>El archivo se guardará en la carpeta de trabajo:<br><code>${esc(E.carpeta)}</code></p>
     <label class="l" for="dlg-nom">Nombre del archivo</label><input type="text" id="dlg-nom" value="${esc(nombre)}" spellcheck="false">
     <div id="dlg-ex"></div>
     <p class="hint">Vista previa (primeras líneas):</p><div class="out" style="max-height:200px">${esc(contenido.slice(0, 1500))}${contenido.length > 1500 ? "\n…" : ""}</div>`;
  const comprobar = async () => {
    let txt = "";
    try { txt = (await api("/api/existe", {nombre: $("#dlg-nom").value})).existe
      ? '<div class="note warn"><b>Ese archivo ya existe y se sustituirá.</b> Antes se guardará una copia en <b>_copias_seguridad</b>.</div>'
      : '<div class="note ok">Se creará un archivo nuevo. No se modifica ningún otro archivo.</div>'; }
    catch (e) { txt = `<div class="note">${esc(e.message)}</div>`; }
    if ($("#dlg-ex")) $("#dlg-ex").innerHTML = txt;
  };
  setTimeout(() => { comprobar(); $("#dlg-nom").oninput = comprobar; }, 0);
  const ok = await dialogo("¿Guardar el archivo?", cuerpo, [["Cancelar", false], ["Confirmar y guardar", true, "red"]], () => $("#dlg-nom").value);
  if (!ok) return false;
  try { const r = await api("/api/escribir", {nombre: ok, contenido, confirmado: true, motivo});
    await dialogo("Guardado", `<p>✓ Se ha guardado <b>${esc(r.nombre)}</b>.${r.copia ? ` La versión anterior está en <code>_copias_seguridad/${esc(r.copia)}</code>.` : ""}</p><p>Puedes abrirlo desde el Explorador de archivos (o el Finder).</p>`, [["Abrir carpeta", false, ""], ["Aceptar", true, "dark"]]).then(v => { if (v === false) abrirCarpeta(); });
    refrescar(); return true;
  } catch (e) { await dialogo("No se ha guardado", `<div class="note">${esc(e.message)}</div>`, [["Aceptar", true, "dark"]]); return false; }
}

/* ---------- ejercicio 2 ---------- */
$("#e2-all").onclick = () => $$("#e2-files input").forEach(x => x.checked = true);
$("#e2-none").onclick = () => $$("#e2-files input").forEach(x => x.checked = false);
$("#e2-stop").onclick = () => { parar = true; $("#e2-st").textContent = "Deteniendo al terminar el correo actual…"; };
function tablaCorreos() {
  const rev = filas.filter(f => f.revisar).length;
  $("#e2-out").innerHTML = `<h2>Resultado (${filas.length} correos)</h2>
    <div class="tw"><table><thead><tr><th>Archivo</th><th>Remitente</th><th>Asunto</th><th>Resumen</th><th>Categoría</th><th>Urgencia</th><th>Acción sugerida</th></tr></thead><tbody>
    ${filas.map((f, i) => `<tr><td>${esc(f.archivo)}${f.revisar ? `<br><span class="rev">⚠ revisar ${esc(f.revisar)}</span>` : ""}</td><td>${esc(f.remitente)}</td><td>${esc(f.asunto)}</td>
      <td contenteditable="true" data-i="${i}" data-k="resumen">${esc(f.resumen)}</td><td contenteditable="true" data-i="${i}" data-k="categoria">${esc(f.categoria)}</td>
      <td class="u-${esc(f.urgencia)}" contenteditable="true" data-i="${i}" data-k="urgencia">${esc(f.urgencia)}</td><td contenteditable="true" data-i="${i}" data-k="accion">${esc(f.accion)}</td></tr>`).join("")}
    </tbody></table></div>
    <p class="hint">Puedes corregir cualquier celda haciendo clic en ella antes de guardar. ${rev ? `<b class="rev">${rev} fila(s) marcadas para revisar:</b> el modelo no respondió con el formato pedido.` : ""}</p>
    <div class="row"><label><input type="radio" name="sep" value=";" checked> Separador «;» (Excel en español)</label><label><input type="radio" name="sep" value=","> Separador «,» (R, Python, Excel en inglés)</label></div>
    <div class="row" style="margin-top:10px"><button class="btn red" type="button" id="e2-save">Guardar resumen_correos.csv…</button></div>
    <div class="note"><b>Para comentar en clase:</b> ¿coincide la urgencia con tu criterio? ¿Alguna categoría es dudosa? Repite con otro modelo y compara las dos tablas.</div>`;
  $$("#e2-out td[contenteditable]").forEach(td => td.oninput = () => { filas[td.dataset.i][td.dataset.k] = td.textContent.trim(); });
  $("#e2-save").onclick = async () => {
    const sep = ($("input[name=sep]:checked") || {}).value || ";";
    const r = await api("/api/ej/csv", {filas, separador: sep});
    guardarConConfirmacion("resumen_correos.csv", r.csv, `ejercicio 2, ${filas.length} correos`);
  };
}
$("#e2-go").onclick = async () => {
  if (!(await listo())) return; const ns = marcados("#e2-files"); if (!ns.length) return alert("Marca al menos un correo.");
  const cats = $("#e2-cat").value.split(","); filas = []; parar = false;
  $("#e2-go").disabled = true; $("#e2-stop").hidden = false; $("#e2-prog").hidden = false; $("#e2-out").innerHTML = "";
  const t0 = Date.now();
  for (let i = 0; i < ns.length && !parar; i++) {
    $("#e2-st").innerHTML = `<span class="spin"></span> Correo ${i + 1} de ${ns.length}: ${esc(ns[i])}`;
    $("#e2-prog i").style.width = (i / ns.length * 100) + "%";
    try { filas.push(await api("/api/ej/correo", {nombre: ns[i], categorias: cats})); }
    catch (e) { aviso("#e2-out", "", esc(e.message)); break; }
    tablaCorreos();
  }
  $("#e2-prog i").style.width = "100%";
  $("#e2-st").textContent = `${filas.length} correo(s) en ${Math.round((Date.now() - t0) / 1000)} s.` + (parar ? " (detenido)" : "");
  $("#e2-go").disabled = false; $("#e2-stop").hidden = true;
};

/* ---------- ejercicio 3 ---------- */
const P3 = [["Corregir ortografía", "Corrige la ortografía, las tildes y la puntuación. No cambies el contenido ni el orden."],
  ["Tono formal", "Reescribe el texto en un tono formal y claro, adecuado para enviarlo a la dirección de la empresa."],
  ["Lista de tareas", "Convierte el texto en una lista de tareas con responsable y plazo. Si no hay responsable o plazo, escribe «por definir»."],
  ["Traducir al inglés", "Traduce el texto al inglés, manteniendo nombres, cifras y formato."]];
$("#e3-pre").innerHTML = P3.map((p, i) => `<option value="${i}">${esc(p[0])}</option>`).join("");
$("#e3-ins").value = P3[0][1];
$("#e3-pre").onchange = () => $("#e3-ins").value = P3[$("#e3-pre").value][1];
$("#e3-go").onclick = async () => {
  if (!(await listo())) return; const nombre = $("#e3-file").value; if (!nombre) return;
  ocupado("#e3-go", "#e3-st", true);
  try {
    const r = await api("/api/ej/modificar", {nombre, instruccion: $("#e3-ins").value});
    const d = r.diferencias, seg = d.segmentos;
    const marcado = seg.map(([o, t]) => o === "=" ? esc(t) : o === "-" ? `<del>${esc(t)}</del>` : `<ins>${esc(t)}</ins>`).join("");
    const pares = [];
    for (let i = 0; i < seg.length; i++) {
      if (seg[i][0] === "=") continue;
      const quita = seg[i][0] === "-" ? seg[i][1] : "";
      let pone = seg[i][0] === "+" ? seg[i][1] : "";
      if (seg[i][0] === "-" && seg[i + 1] && seg[i + 1][0] === "+") { i++; pone = seg[i][1]; }
      pares.push([quita, pone]);
    }
    const filas = pares.slice(0, 60).map(([q, n], i) => `<tr><td>${i + 1}</td><td>${q.trim() ? `<span class="chip-del">${esc(q)}</span>` : "—"}</td><td>${n.trim() ? `<span class="chip-add">${esc(n)}</span>` : "—"}</td></tr>`).join("");
    $("#e3-out").innerHTML = `<h2>Cambios propuestos (${d.cambios} cambios · ${d.parecido} % igual al original)</h2>
      <div class="note" style="margin:0 0 8px"><b>Cómo leerlo:</b> <span class="chip-add">lo que se añade</span> · <span class="chip-del">lo que se quita</span>. Además del color, lo añadido va <u>subrayado</u> y lleva «＋», y lo quitado va <s>tachado</s> y lleva «－».</div>
      <div class="vistas" role="group" aria-label="Cambiar de vista"><button type="button" aria-pressed="true" data-vista="marc">Cambios marcados</button><button type="button" aria-pressed="false" data-vista="orig">Original</button><button type="button" aria-pressed="false" data-vista="nuevo">Texto nuevo</button></div>
      <div class="diff" id="v-marc">${marcado}</div><div class="diff" id="v-orig" hidden>${esc(r.original)}</div><div class="diff" id="v-nuevo" hidden>${esc(r.nuevo)}</div>
      ${filas ? `<details class="ayuda" open><summary>Lista de cambios (antes → después)</summary><table class="cambios"><thead><tr><th>N.º</th><th>Antes</th><th>Después</th></tr></thead><tbody>${filas}</tbody></table>${pares.length > 60 ? `<p class="hint">Se muestran los 60 primeros de ${pares.length}.</p>` : ""}</details>` : ""}
      <p class="hint">Todavía no se ha guardado nada. ${r.segundos} s.</p>
      <div class="confirm"><b>¿Qué hacemos con la propuesta?</b>
        <div class="row" style="margin-top:10px"><button class="btn red" type="button" id="e3-new">Guardar como ${esc(r.sugerido)} (recomendado)</button>
        ${r.se_puede_sustituir ? `<button class="btn" type="button" id="e3-rep">Sustituir el original (con copia de seguridad)</button>` : ""}
        <button class="btn" type="button" id="e3-no">Descartar</button></div></div>`;
    $$("#e3-out .vistas button").forEach(bt => bt.onclick = () => { $$("#e3-out .vistas button").forEach(x => x.setAttribute("aria-pressed", x === bt)); ["marc", "orig", "nuevo"].forEach(k => $("#v-" + k).hidden = k !== bt.dataset.vista); });
    $("#e3-new").onclick = () => guardarConConfirmacion(r.sugerido, r.nuevo, "ejercicio 3: " + $("#e3-ins").value.slice(0, 80));
    if ($("#e3-rep")) $("#e3-rep").onclick = () => guardarConConfirmacion(nombre, r.nuevo, "ejercicio 3 (sustitución): " + $("#e3-ins").value.slice(0, 80));
    $("#e3-no").onclick = () => { $("#e3-out").innerHTML = '<div class="note ok">Propuesta descartada. No se ha modificado ningún archivo.</div>'; };
  } catch (e) { aviso("#e3-out", "", esc(e.message)); }
  ocupado("#e3-go", "#e3-st", false);
};

/* ---------- ejercicio 4 ---------- */
const P4 = [["Borradores de respuesta", "Lee los correos que hablan de reclamaciones y escribe un archivo respuestas_reclamaciones.md con un borrador de respuesta cortés para cada uno."],
  ["Informe para dirección", "Lee todos los correos y escribe informe_semana.md con: número de correos por tipo, los tres más urgentes y una recomendación."],
  ["Inventario", "Lista los archivos de la carpeta y dime en una tabla qué contiene cada uno, en una línea."]];
$("#e4-presets").innerHTML = P4.map((p, i) => `<button class="btn" type="button" data-i="${i}">${esc(p[0])}</button>`).join("");
$("#e4-presets").onclick = e => { const b = e.target.closest("button"); if (b) $("#e4-q").value = P4[b.dataset.i][1]; };
function burbuja(cls, html) { const d = document.createElement("div"); d.className = "msg " + cls; d.innerHTML = html; $("#e4-chat").appendChild(d); $("#e4-chat").scrollTop = 1e9; return d; }
$("#e4-new").onclick = () => { conv = []; $("#e4-chat").innerHTML = '<p class="hint" style="margin:4px">Conversación nueva.</p>'; };
$("#e4-go").onclick = async () => {
  if (!(await listo())) return; const q = $("#e4-q").value.trim(); if (!q) return;
  if (!conv.length) $("#e4-chat").innerHTML = "";
  conv.push({role: "user", content: q}); burbuja("u", "<b>Tú:</b> " + esc(q));
  ocupado("#e4-go", "#e4-st", true);
  try {
    for (let paso = 0; paso < 12; paso++) {
      const r = await api("/api/libre", {mensajes: conv});
      if (!r.llamadas || !r.llamadas.length) { conv.push({role: "assistant", content: r.contenido}); burbuja("a", "<b>Asistente:</b> " + esc(r.contenido || "(sin respuesta)")); break; }
      conv.push({role: "assistant", content: r.contenido || "", tool_calls: r.llamadas});
      for (const ll of r.llamadas) {
        const nom = ll.function.name; let args = {}; try { args = typeof ll.function.arguments === "string" ? JSON.parse(ll.function.arguments || "{}") : (ll.function.arguments || {}); } catch (e) {}
        let res;
        if (nom === "escribir_archivo") {
          burbuja("t", `✎ El asistente quiere escribir <b>${esc(args.nombre)}</b> (${(args.contenido || "").length} caracteres).`);
          const ok = await guardarConConfirmacion(args.nombre || "salida.md", args.contenido || "", "ejercicio 4: " + q.slice(0, 80));
          res = ok ? "El usuario confirmó y el archivo se guardó." : "El usuario NO autorizó guardar el archivo. No lo intentes de nuevo salvo que te lo pida.";
          burbuja("t", ok ? "✓ Guardado con tu confirmación." : "✗ No se guardó (no lo confirmaste).");
        } else {
          burbuja("t", nom === "leer_archivo" ? `📄 Leyendo <b>${esc(args.nombre)}</b>…` : "📁 Consultando la lista de archivos…");
          res = (await api("/api/herramienta", {nombre: nom, argumentos: args})).resultado;
          if (String(res).startsWith("ERROR")) burbuja("t", "⚠ " + esc(res));
        }
        conv.push({role: "tool", tool_call_id: ll.id, name: nom, content: String(res)});
      }
      if (paso === 11) burbuja("t", "Se alcanzó el máximo de 12 pasos. Pide algo más concreto.");
    }
  } catch (e) { burbuja("t", "⚠ " + esc(e.message)); }
  ocupado("#e4-go", "#e4-st", false);
};

/* ---------- registro ---------- */
$("#reg-go").onclick = async () => { try { const r = await api("/api/registro"); $("#reg-out").textContent = r.texto || "(todavía no hay acciones registradas)"; } catch (e) { $("#reg-out").textContent = e.message; } };

estado().catch(e => document.body.insertAdjacentHTML("afterbegin", `<div class="note">${esc(e.message)}</div>`));
</script></body></html>
"""


# --------------------------------------------------------------------------------------
# Arranque
# --------------------------------------------------------------------------------------
def main():
    if sys.version_info < (3, 8):
        print("Este asistente necesita Python 3.8 o posterior. Instala una versión reciente desde python.org.")
        input("Pulsa Intro para cerrar…")
        return
    args = sys.argv[1:]
    cargar_config()
    if "--carpeta" in args:
        i = args.index("--carpeta")
        if i + 1 < len(args):
            ok, msg = validar_carpeta(args[i + 1])
            if ok:
                ESTADO["carpeta"] = Path(msg)
            else:
                print("Aviso:", msg)
    servidor = None
    for puerto in PUERTOS:
        try:
            servidor = ThreadingHTTPServer((HOST, puerto), Manejador)
            break
        except OSError:
            continue
    if not servidor:
        print("No hay ningún puerto libre entre 8765 y 8775. ¿Tienes ya abierto el asistente en otra ventana?")
        input("Pulsa Intro para cerrar…")
        return
    direccion = f"http://{HOST}:{servidor.server_address[1]}/"
    linea = "=" * 66
    print(linea)
    print(f"  ASISTENTE DE CARPETA · IA LOCAL  (versión {VERSION}, Python {sys.version.split()[0]})")
    print(linea)
    print(f"  Abre en el navegador:  {direccion}")
    print("  (Se abrirá solo en unos segundos.)")
    print()
    print("  NO CIERRES ESTA VENTANA mientras haces los ejercicios.")
    print("  Para terminar: cierra esta ventana o pulsa Ctrl + C.")
    print(linea)
    if "--sin-navegador" not in args:
        threading.Timer(1.2, lambda: webbrowser.open(direccion)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nAsistente cerrado. Puedes cerrar esta ventana.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    try:
        main()
    except Exception as exc:  # que la ventana no se cierre sin explicar el problema
        print("\nSe ha producido un error al arrancar el asistente:", exc)
        input("Pulsa Intro para cerrar…")
