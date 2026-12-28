"""Prueba independiente: python -m experimentos.prueba_final."""

from collections.abc import Sequence
from csv import DictWriter
from dataclasses import asdict, dataclass, fields
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import Final

from agentes import AgenteAleatorio, AgenteRiegoFijo, AgenteRiegoPorUmbral
from entorno import Simulador
from entorno.trazabilidad import trazar_temporada
from servicios import cargar_modelo
from servicios.reportes_prueba_final import graficar_prueba_final

SEMILLAS_PRUEBA: Final = range(200_000, 200_100)
DESPLAZAMIENTO_ALEATORIO: Final = 300_000
_MODELOS: Final = {"Q-Learning C2": "q_learning", "SARSA C2": "sarsa"}


@dataclass(frozen=True, slots=True)
class TemporadaFinal:
    agente: str
    semilla_climatica: int
    semilla_aleatoria: int | None
    recompensa_total: float
    crecimiento_final: float
    salud_final: int
    agua_acumulada: int
    supervivencia: bool
    dias_optimos: int
    dias_ejecutados: int


@dataclass(frozen=True, slots=True)
class ResumenFinal:
    agente: str
    temporadas: int
    recompensa_promedio: float
    crecimiento_promedio: float
    salud_promedio: float
    agua_promedio: float
    supervivencia_porcentaje: float
    dias_optimos_promedio: float
    dias_ejecutados_promedio: float


def ejecutar_prueba_final(raiz: str | Path) -> tuple[ResumenFinal, ...]:
    """Carga las políticas C2 ya seleccionadas y evalúa 100 semillas por agente."""
    inicio = perf_counter()
    raiz = Path(raiz)
    seleccion = json.loads((raiz / "modelos" / "seleccionados.json").read_text(encoding="utf-8"))
    politicas = {}
    modelos = {}
    for nombre, algoritmo in _MODELOS.items():
        datos = seleccion[algoritmo]
        ruta_relativa = f"modelos/{algoritmo}_C2.json"
        if datos["identificador"] != "C2" or datos["modelo"] != ruta_relativa:
            raise ValueError(f"El modelo seleccionado para {algoritmo} no coincide con C2.")
        ruta = raiz / ruta_relativa
        modelo = cargar_modelo(ruta)
        if (modelo.configuracion.algoritmo, modelo.configuracion.identificador) != (algoritmo, "C2"):
            raise ValueError(f"Los metadatos de {ruta_relativa} no coinciden con la selección.")
        politicas[nombre] = partial(modelo.agente.seleccionar_accion, entrenamiento=False)
        modelos[nombre] = {"ruta": ruta_relativa, "sha256": sha256(ruta.read_bytes()).hexdigest()}
    politicas["Riego fijo"] = AgenteRiegoFijo().seleccionar_accion
    politicas["Riego por umbral"] = AgenteRiegoPorUmbral().seleccionar_accion

    grupos: dict[str, list[TemporadaFinal]] = {}
    for semilla in SEMILLAS_PRUEBA:
        semilla_aleatoria = semilla + DESPLAZAMIENTO_ALEATORIO
        politicas["Aleatorio"] = AgenteAleatorio(semilla_aleatoria).seleccionar_accion
        for nombre, politica in politicas.items():
            simulador = Simulador(semilla)
            for _ in trazar_temporada(simulador, politica):
                pass
            final = simulador.estado
            grupos.setdefault(nombre, []).append(TemporadaFinal(
                nombre, semilla, semilla_aleatoria if nombre == "Aleatorio" else None,
                final.recompensa_acumulada, final.crecimiento, final.salud, final.agua_acumulada,
                final.salud > 0, final.dias_humedad_optima, final.dia,
            ))

    temporadas = [registro for grupo in grupos.values() for registro in grupo]
    resumenes = tuple(_resumir(nombre, grupo) for nombre, grupo in grupos.items())
    salida = raiz / "resultados" / "prueba_final"
    salida.mkdir(parents=True, exist_ok=True)
    _exportar_csv(salida / "temporadas.csv", TemporadaFinal, temporadas)
    _exportar_csv(salida / "resumen.csv", ResumenFinal, resumenes)
    graficar_prueba_final(salida, resumenes)
    metadatos = {
        "etapa": "prueba_final_independiente",
        "semillas_climaticas": list(SEMILLAS_PRUEBA),
        "desplazamiento_semilla_aleatoria": DESPLAZAMIENTO_ALEATORIO,
        "agentes": list(grupos),
        "modelos": modelos,
        "politica_modelos": {"epsilon_efectivo": 0, "desempate": "menor código", "aprendizaje": False},
        "temporadas_por_agente": {nombre: len(grupo) for nombre, grupo in grupos.items()},
        "temporadas_ejecutadas": len(temporadas),
        "segundos_ejecucion": perf_counter() - inicio,
    }
    (salida / "protocolo.json").write_text(
        json.dumps(metadatos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return resumenes


def _resumir(nombre: str, registros: Sequence[TemporadaFinal]) -> ResumenFinal:
    return ResumenFinal(
        nombre, len(registros),
        mean(fila.recompensa_total for fila in registros),
        mean(fila.crecimiento_final for fila in registros),
        mean(fila.salud_final for fila in registros),
        mean(fila.agua_acumulada for fila in registros),
        100 * mean(fila.supervivencia for fila in registros),
        mean(fila.dias_optimos for fila in registros),
        mean(fila.dias_ejecutados for fila in registros),
    )


def _exportar_csv(
    ruta: Path, tipo: type[TemporadaFinal] | type[ResumenFinal],
    filas: Sequence[TemporadaFinal | ResumenFinal],
) -> None:
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = DictWriter(archivo, fieldnames=[campo.name for campo in fields(tipo)])
        escritor.writeheader()
        escritor.writerows(asdict(fila) for fila in filas)


if __name__ == "__main__":
    ejecutar_prueba_final(Path(__file__).resolve().parents[1])
