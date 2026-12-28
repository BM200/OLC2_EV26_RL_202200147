"""Ejecuta la sección G con: python -m experimentos.experimentacion."""

from dataclasses import asdict
from itertools import chain
import json
from pathlib import Path
from time import perf_counter

from servicios.persistencia import guardar_modelo
from servicios.reportes import exportar_validacion_csv, generar_graficas

from .configuraciones import SEMILLAS_VALIDACION, configuraciones_experimentales
from .entrenamiento import entrenar, exportar_registros_csv
from .evaluacion import (
    ResumenValidacion,
    resumir_validacion,
    seleccionar_configuraciones,
    validar_configuracion,
)


def ejecutar_experimento(
    raiz: str | Path, *, episodios: int = 2000
) -> tuple[ResumenValidacion, ...]:
    """Entrena, valida y conserva las políticas originales de las seis configuraciones."""
    inicio = perf_counter()
    configuraciones = configuraciones_experimentales(episodios)
    raiz = Path(raiz)
    modelos = raiz / "modelos"
    entrenamiento = raiz / "resultados" / "entrenamiento"
    validacion = raiz / "resultados" / "validacion"
    graficas = raiz / "resultados" / "graficas"
    for directorio in (modelos, entrenamiento, validacion, graficas):
        directorio.mkdir(parents=True, exist_ok=True)

    entrenamientos = []
    temporadas = []
    resumenes = []
    tiempos = {}
    rutas_modelos = {}
    for configuracion in configuraciones:
        inicio_entrenamiento = perf_counter()
        resultado = entrenar(configuracion)
        clave = (configuracion.algoritmo, configuracion.identificador)
        nombre = "_".join(clave)
        tiempos[nombre] = perf_counter() - inicio_entrenamiento
        entrenamientos.append(resultado)
        registros = validar_configuracion(resultado)
        temporadas.extend(registros)
        resumenes.append(resumir_validacion(registros))
        ruta_modelo = modelos / f"{nombre}.json"
        guardar_modelo(ruta_modelo, resultado)
        rutas_modelos[clave] = ruta_modelo.relative_to(raiz).as_posix()

    exportar_registros_csv(
        entrenamiento / "episodios.csv",
        chain.from_iterable(resultado.registros for resultado in entrenamientos),
    )
    exportar_validacion_csv(validacion, temporadas, resumenes)
    generar_graficas(graficas, entrenamientos, resumenes)

    seleccion = seleccionar_configuraciones(resumenes)
    _guardar_json(modelos / "seleccionados.json", {
        algoritmo: {
            "identificador": resumen.identificador,
            "modelo": rutas_modelos[algoritmo, resumen.identificador],
            "recompensa_promedio": resumen.recompensa_promedio,
        }
        for algoritmo, resumen in seleccion.items()
    })
    _guardar_json(raiz / "resultados" / "protocolo.json", {
        "configuraciones": [asdict(configuracion) for configuracion in configuraciones],
        "semillas_climaticas_entrenamiento": list(range(episodios)),
        "semillas_climaticas_validacion": list(SEMILLAS_VALIDACION),
        "criterio": "Mayor recompensa promedio de validación; en empate exacto, menor identificador.",
        "episodios_ejecutados": sum(len(resultado.registros) for resultado in entrenamientos),
        "temporadas_validadas": len(temporadas),
        "segundos_entrenamiento_por_configuracion": tiempos,
        "segundos_entrenamiento": sum(tiempos.values()),
        "segundos_ejecucion": perf_counter() - inicio,
    })
    return tuple(resumenes)


def _guardar_json(ruta: Path, contenido: dict) -> None:
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ejecutar_experimento(Path(__file__).resolve().parents[1])
