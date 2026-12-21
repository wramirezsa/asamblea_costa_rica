"""
Refresco del sitio en un solo paso: corre el ETL en orden y deja un informe.

Pensado para correr solo, una vez al dia (ver docs/test-playbook.md para
programarlo). Hace lo que antes habia que hacer a mano:

    fetch_diputados   padron oficial (detecta altas, bajas o cambios)
    fetch_directorio  Directorio Legislativo
    fetch_actividad   leyes, mociones e intervenciones
    fetch_gasto       remuneracion y combustible por diputacion
    fetch_actas       actas nuevas del Plenario y las que seguian sin texto
    publish_web       payload del sitio

Con --completo agrega fotos, banderas y colores (cambian muy poco).

Reglas, las mismas del resto del ETL:

- Un paso que falla detiene todo: preferimos el ultimo dato bueno a publicar
  datos a medias. El sitio sigue mostrando lo anterior, con su fecha.
- Nada se corrige solo. Lo que pide ojo humano (otra cantidad de
  diputaciones, nombres de acta sin resolver, votaciones no publicables) se
  reporta y el script termina con codigo 2, para que el programador de tareas
  lo marque como "requiere atencion".

El SharePoint de la Asamblea (www.asamblea.go.cr) solo acepta conexiones
desde Costa Rica; el SIL+ responde desde cualquier lado (ADR-024). Por eso
se puede correr por fuente: la nube corre `--fuentes sil` y una computadora
en el pais corre `--fuentes sharepoint`.

Uso:
    python etl/actualizar.py
    python etl/actualizar.py --completo
    python etl/actualizar.py --fuentes sil          # solo actas (asi corre la nube)
    python etl/actualizar.py --fuentes sharepoint   # todo lo demas
    python etl/actualizar.py --fuentes sharepoint --completo --subir
        # asi corre la tarea programada en Costa Rica: al terminar bien hace
        # commit y push de data/ y el push publica el sitio. Corre en una
        # copia del repo dedicada a eso, no en la de trabajo (ADR-024).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# Programada, la tarea corre sin consola: se fija utf-8 aqui para no depender
# de PYTHONIOENCODING (los nombres de las actas traen tildes).
if sys.stdout is not None:  # con pythonw.exe no hay consola: stdout es None
    sys.stdout.reconfigure(encoding="utf-8")
# Sin consola propia, cada git o paso abriría una ventana nueva (que además
# se puede cerrar sin querer y cortar la corrida). Así no se abre ninguna.
SIN_VENTANA = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}

RAIZ = Path(__file__).resolve().parent.parent
ETL = RAIZ / "etl"
PROCESADO = RAIZ / "data" / "processed"
BITACORA = RAIZ / "data" / "bitacora"

# Las actas tardan en publicarse: se revisa una ventana hacia atras para
# levantar las que el dia anterior todavia no tenian texto.
VENTANA_ACTAS_DIAS = 14

# Con las fuentes repartidas entre la nube y una computadora en el pais, una
# parte puede quedarse vieja sin que nada falle. Pasado este plazo se avisa.
VIGENCIA_DIAS = 7

# --subir: lo que escribe el ETL y con que marca se reconocen sus commits.
RUTAS_DATOS = ["data/raw", "data/processed", "data/assets"]
# Desde 2026-12 la computadora en Costa Rica sube todo, actas incluidas
# (ADR-033). Los commits viejos «Datos (SharePoint):» tambien son suyos.
PREFIJO_COMMIT = "Datos (Costa Rica):"
PREFIJOS_PROPIOS = (PREFIJO_COMMIT, "Datos (SharePoint):")


def pasos(completo: bool, fuentes: str) -> list[list[str]]:
    desde = (date.today() - timedelta(days=VENTANA_ACTAS_DIAS)).isoformat()
    lista = []
    if fuentes in ("todas", "sharepoint"):
        lista += [["fetch_diputados.py"], ["fetch_directorio.py"]]
        if completo:
            lista += [["fetch_assets.py"], ["derive_colores.py"]]
        lista += [["fetch_actividad.py"], ["fetch_gasto.py"], ["fetch_vehiculos_viajes.py"]]
    if fuentes in ("todas", "sil"):
        lista += [["fetch_actas.py", "--desde", desde, "--solo-nuevas"]]
    lista += [["publish_web.py"]]
    return lista


def correr(paso: list[str], registro) -> bool:
    entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    inicio = datetime.now()
    r = subprocess.run([sys.executable, str(ETL / paso[0]), *paso[1:]], cwd=RAIZ,
                       env=entorno, capture_output=True, text=True, encoding="utf-8",
                       **SIN_VENTANA)
    segundos = (datetime.now() - inicio).seconds
    registro.write(f"\n===== {' '.join(paso)} ({segundos} s, codigo {r.returncode}) =====\n")
    registro.write(r.stdout)
    if r.stderr:
        registro.write("\n--- stderr ---\n" + r.stderr)
    estado = "ok" if r.returncode == 0 else f"FALLO (codigo {r.returncode})"
    print(f"  {' '.join(paso):<45} {segundos:>4} s  {estado}")
    return r.returncode == 0


def revisar() -> list[str]:
    """Lo que necesita ojo humano despues de una corrida exitosa."""
    avisos = []
    dips = json.loads((PROCESADO / "diputados.json").read_text(encoding="utf-8"))
    if len(dips["diputados"]) != 57:
        avisos.append(f"El padron trae {len(dips['diputados'])} diputaciones, no 57.")
    for a in dips.get("advertencias") or []:
        avisos.append(f"Padron: {a}")

    gasto = json.loads((PROCESADO / "gasto.json").read_text(encoding="utf-8"))
    for nombre, veces in gasto.get("variantes_sin_resolver", {}).items():
        avisos.append(f"Nombre en datos de gasto sin resolver «{nombre}» ({veces} archivos).")
    for a in gasto.get("avisos", []):
        if "resueltas, no 57" not in a:  # ya cubierto por el aviso del nombre
            avisos.append(f"Gasto: {a}")

    actas = json.loads((PROCESADO / "actas_plenario.json").read_text(encoding="utf-8"))
    for variante, info in actas.get("variantes_sin_resolver", {}).items():
        avisos.append(
            f"Nombre de acta sin resolver «{variante}» ({info['veces']} veces), "
            f"candidatos {info['candidatos']}: revisar y, si es inequivoco, agregarlo a "
            "data/curated/equivalencias_nombres.json."
        )
    r = actas["resumen"]
    if r["votaciones"] != r["votaciones_publicables"]:
        avisos.append(f"{r['votaciones'] - r['votaciones_publicables']} votaciones no publicables.")
    # Se mira el indice del SIL+, no `sin_documento`: ese solo cubre la
    # ventana de esta corrida, y un acta que nunca trae texto saldria de la
    # ventana sin que nadie se entere.
    procesadas = {str(s["sil"]["Id_Orden_Dia"]) for s in actas["sesiones"]}
    indice = json.loads((RAIZ / "data" / "raw" / "actas" / "indice_sil.json")
                        .read_text(encoding="utf-8"))
    limite = (date.today() - timedelta(days=VENTANA_ACTAS_DIAS)).isoformat()
    viejas = []
    for f in indice:
        d, m, a = f["Fecha_Sesion"][:10].split("/")
        if str(f["Id_Orden_Dia"]) not in procesadas and f"{a}-{m}-{d}" < limite:
            viejas.append(f"{f['Nombre_Tipo'].lower()} #{f['Numero_Sesion_1']} ({a}-{m}-{d})")
    if viejas:
        avisos.append(f"Actas que llevan mas de {VENTANA_ACTAS_DIAS} dias sin texto: {viejas}.")

    # Lo que esta corrida no refresco puede llevar dias sin actualizarse.
    actividad = json.loads((PROCESADO / "actividad.json").read_text(encoding="utf-8"))
    ahora = datetime.now(timezone.utc)
    for nombre, cuando, como in (
        ("Padron", dips.get("generado"), "--fuentes sharepoint"),
        ("Actividad legislativa", actividad.get("generado"), "--fuentes sharepoint"),
        ("Gasto", gasto.get("_extraido"), "--fuentes sharepoint"),
        ("Actas", actas.get("_extraido"), "--fuentes sil"),
    ):
        if cuando and (ahora - datetime.fromisoformat(cuando)).days > VIGENCIA_DIAS:
            donde = (" en una computadora en Costa Rica: el SharePoint no responde "
                     "desde fuera del pais (ADR-024)") if "sharepoint" in como else ""
            avisos.append(f"{nombre}: sin actualizar desde {cuando[:10]} (mas de "
                          f"{VIGENCIA_DIAS} dias). Correr `python etl/actualizar.py "
                          f"{como}`{donde}.")
    return avisos


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True,
                          encoding="utf-8", **SIN_VENTANA)


def esperar_red(registro, limite_s: int = 180) -> bool:
    """Al salir de suspensión la tarea arranca antes que el Wi-Fi (2026-11-24:
    proceso muerto a los 16 s, red lista a los 50 s). Espera hasta 3 minutos."""
    import socket
    import time
    inicio = time.monotonic()
    while True:
        try:
            socket.create_connection(("github.com", 443), timeout=5).close()
            espera = int(time.monotonic() - inicio)
            if espera:
                registro.write(f"Red disponible tras {espera} s de espera.\n")
            return True
        except OSError:
            if time.monotonic() - inicio > limite_s:
                registro.write(f"Sin red despues de {limite_s} s.\n")
                return False
            time.sleep(10)


def ya_subido_hoy() -> bool:
    """La tarea corre varias veces al día como respaldo: si una ya subió los
    datos de hoy, las siguientes no repiten la extracción."""
    hoy = f"{PREFIJO_COMMIT} actualizacion desde Costa Rica del {date.today()}"
    return hoy in git("log", "--format=%s", "-50", "origin/main").stdout.splitlines()


def _fallo_git(registro, paso: str, r: subprocess.CompletedProcess) -> list[str]:
    registro.write(f"\n--- git {paso} ---\n{r.stdout}{r.stderr}")
    detalle = (r.stderr or r.stdout).strip().splitlines()
    return [f"No se subieron los datos: fallo `git {paso}`"
            f"{': ' + detalle[-1][:160] if detalle else ''}."]


def preparar_subida(registro) -> list[str]:
    """Antes de extraer: la copia tiene que estar en main, sin commits ajenos
    sin subir, y al dia con GitHub (codigo nuevo y actas del bot).

    Pensado para una copia del repo dedicada a la tarea programada, no para
    la copia de trabajo de una persona. Igual, ante cualquier duda no sigue y
    avisa: nunca sube trabajo que no sea del ETL.
    """
    r = git("rev-parse", "--abbrev-ref", "HEAD")
    if r.returncode != 0:
        return _fallo_git(registro, "rev-parse", r)
    if r.stdout.strip() != "main":
        return [f"No se subieron los datos: la copia esta en «{r.stdout.strip()}», no en main."]
    # Restos de una corrida cortada (ventana cerrada, suspensión): si solo son
    # salidas del ETL, se descartan, porque esta corrida las regenera. El
    # 2026-10-31 una corrida cortada frenó las siguientes nueve (ADR-031).
    # Cualquier otro cambio local sí detiene todo: nunca se toca trabajo ajeno.
    sucios = [linea[3:].strip().strip('"') for linea in git("status", "--porcelain").stdout.splitlines()]
    if sucios:
        ajenos_locales = [s for s in sucios if not any(s.startswith(p + "/") or s == p for p in RUTAS_DATOS)]
        if ajenos_locales:
            return [f"No se subieron los datos: hay {len(sucios)} archivo(s) modificados en la copia, "
                    f"no todos del ETL («{ajenos_locales[0]}»). Revisarlos a mano."]
        git("checkout", "--", *RUTAS_DATOS)
        git("clean", "-fdq", "--", *RUTAS_DATOS)
        aviso = (f"Se descartaron {len(sucios)} archivo(s) que dejo a medias una corrida "
                 f"anterior cortada (solo salidas del ETL); esta corrida los regenera.")
        registro.write(f"\n{aviso}\n")
        print(f"  {aviso}")
    r = git("fetch", "-q", "origin", "main")
    if r.returncode != 0:
        return _fallo_git(registro, "fetch", r)
    ajenos = [m for m in git("log", "--format=%s", "origin/main..HEAD").stdout.splitlines()
              if not m.startswith(PREFIJOS_PROPIOS)]
    if ajenos:
        return [f"No se subieron los datos: hay {len(ajenos)} commit(s) locales sin subir "
                f"que no son de datos («{ajenos[0][:60]}»). Subirlos o descartarlos a mano."]
    r = git("pull", "-q", "--rebase", "origin", "main")
    if r.returncode != 0:
        git("rebase", "--abort")
        return _fallo_git(registro, "pull --rebase", r)
    return []


def subir(registro) -> list[str]:
    """Despues de extraer: commit de lo que escribe el ETL y push a main.

    data/curated/ queda fuera: lo edita una persona y nunca se sube solo.
    """
    rutas = [p for p in RUTAS_DATOS if (RAIZ / p).exists()]
    git("add", "--", *rutas)
    if git("diff", "--cached", "--quiet", "--", *rutas).returncode != 0:
        r = git("commit", "-q", "-m",
                f"{PREFIJO_COMMIT} actualizacion desde Costa Rica del {date.today()}",
                "--", *rutas)
        if r.returncode != 0:
            return _fallo_git(registro, "commit", r)
    # El bot pudo haber subido actas mientras tanto: toca otros archivos.
    r = git("pull", "-q", "--rebase", "origin", "main")
    if r.returncode != 0:
        git("rebase", "--abort")
        return _fallo_git(registro, "pull --rebase", r)
    if not git("log", "--format=%s", "origin/main..HEAD").stdout.strip():
        print("  Nada nuevo que subir.")
        return []
    r = git("push", "-q", "origin", "HEAD:main")
    if r.returncode != 0:
        return _fallo_git(registro, "push", r)
    print("  Datos subidos a GitHub: el sitio se publica solo.")
    return []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--completo", action="store_true",
                    help="tambien fotos, banderas y colores (cambian muy poco)")
    ap.add_argument("--fuentes", choices=("todas", "sil", "sharepoint"), default="todas",
                    help="que fuentes consultar (la nube solo alcanza el SIL+)")
    ap.add_argument("--forzar", action="store_true",
                    help="con --subir, extrae aunque hoy ya se hayan subido los datos")
    ap.add_argument("--subir", action="store_true",
                    help="al terminar bien, commit y push de lo extraido a main (la "
                         "computadora en Costa Rica; ADR-024)")
    args = ap.parse_args()
    BITACORA.mkdir(parents=True, exist_ok=True)
    ruta = BITACORA / f"actualizacion-{datetime.now():%Y-%m-%d_%H%M}.log"
    print(f"Actualizacion del {datetime.now():%Y-%m-%d %H:%M} (fuentes: {args.fuentes})"
          f"{' (completa)' if args.completo else ''}")
    with ruta.open("w", encoding="utf-8") as registro:
        if args.subir:
            if not esperar_red(registro):
                print("\n  Sin conexion a internet: no se extrae nada. La proxima corrida lo intenta.")
                return 1
            problemas = preparar_subida(registro)
            if problemas:
                # No se extrae nada: quedarian cambios locales sin poder subir.
                print("\n  REQUIERE ATENCION:\n      - " + "\n      - ".join(problemas))
                return 2
            if args.fuentes != "sil" and not args.forzar and ya_subido_hoy():
                registro.write("Los datos de hoy ya se subieron en una corrida anterior: nada que hacer.\n")
                print("  Los datos de hoy ya se subieron: nada que hacer.")
                return 0
        for paso in pasos(args.completo, args.fuentes):
            if not correr(paso, registro):
                print(f"\n  Se detuvo en {paso[0]}. El sitio sigue con el ultimo dato bueno.")
                print(f"  Detalle: {ruta.relative_to(RAIZ)}")
                return 1
        avisos = revisar()
        if args.subir:
            avisos += subir(registro)
        registro.write("\n===== REVISION =====\n" + "\n".join(avisos or ["sin avisos"]) + "\n")

    actas = json.loads((PROCESADO / "actas_plenario.json").read_text(encoding="utf-8"))["resumen"]
    print(f"\n  {actas['sesiones']} sesiones con acta · {actas['votaciones']} votaciones "
          f"· hasta {actas['hasta']}")
    if avisos:
        print(f"\n  REQUIERE ATENCION ({len(avisos)}):")
        for a in avisos:
            print(f"      - {a}")
        print(f"\n  Bitacora: {ruta.relative_to(RAIZ)}")
        return 2
    print("  Sin avisos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
