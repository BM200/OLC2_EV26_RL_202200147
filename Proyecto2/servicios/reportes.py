"""Exportación de tablas de validación y gráficas PNG sin interfaz gráfica."""

from collections.abc import Sequence
from csv import DictWriter
from dataclasses import asdict, fields
from pathlib import Path

import numpy as np
from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from experimentos.configuraciones import ALGORITMOS
from experimentos.entrenamiento import ResultadoEntrenamiento
from experimentos.evaluacion import RegistroValidacion, ResumenValidacion

_NOMBRES = {"q_learning": "Q-Learning", "sarsa": "SARSA"}
_COLORES = ("#147D76", "#2B5C9A", "#A34D18")


def exportar_validacion_csv(
    directorio: Path,
    registros: Sequence[RegistroValidacion],
    resumenes: Sequence[ResumenValidacion],
) -> None:
    for nombre, tipo, filas in (
        ("temporadas.csv", RegistroValidacion, registros),
        ("resumen.csv", ResumenValidacion, resumenes),
    ):
        with (directorio / nombre).open("w", encoding="utf-8", newline="") as archivo:
            escritor = DictWriter(archivo, fieldnames=[campo.name for campo in fields(tipo)])
            escritor.writeheader()
            escritor.writerows(asdict(fila) for fila in filas)


def generar_graficas(
    directorio: Path,
    entrenamientos: Sequence[ResultadoEntrenamiento],
    resumenes: Sequence[ResumenValidacion],
) -> None:
    for algoritmo in ALGORITMOS:
        figura = Figure(figsize=(10, 4.5), layout="constrained")
        eje = figura.subplots()
        for color, resultado in zip(
            _COLORES,
            (resultado for resultado in entrenamientos if resultado.configuracion.algoritmo == algoritmo),
        ):
            identificador = resultado.configuracion.identificador
            recompensas = [registro.recompensa_total for registro in resultado.registros]
            episodios = range(len(recompensas))
            eje.plot(episodios, recompensas, color=color, alpha=0.25, lw=0.55,
                     label=f"{identificador} · episodio")
            if len(recompensas) >= 100:
                media = np.convolve(recompensas, np.full(100, 0.01), mode="valid")
                eje.plot(range(99, len(recompensas)), media, color=color, lw=1.8,
                         label=f"{identificador} · media móvil (100)")
        eje.set(title=f"{_NOMBRES[algoritmo]} · Entrenamiento", xlabel="Índice de episodio",
                ylabel="Recompensa total (puntos)")
        eje.grid(axis="y", alpha=0.2)
        eje.legend(ncols=2)
        _guardar_png(figura, directorio / f"entrenamiento_{algoritmo}.png")

    figura = Figure(figsize=(8, 4.5), layout="constrained")
    eje = figura.subplots()
    _comparar(eje, resumenes, "recompensa_promedio", "Recompensa media", "Puntos por temporada")
    eje.legend(title="Algoritmo")
    figura.suptitle("Validación · Recompensa")
    _guardar_png(figura, directorio / "validacion_recompensa.png")

    figura = Figure(figsize=(12, 7.5), layout="constrained")
    ejes = figura.subplots(2, 3).flat
    for eje, (campo, titulo, unidad) in zip(ejes, (
        ("agua_promedio", "Riego acumulado", "mm por temporada"),
        ("crecimiento_promedio", "Crecimiento final", "Unidades de crecimiento"),
        ("salud_promedio", "Salud final", "Puntos de salud"),
        ("supervivencia_porcentaje", "Supervivencia", "% de temporadas"),
        ("dias_optimos_promedio", "Humedad óptima", "Días por temporada"),
    )):
        _comparar(eje, resumenes, campo, titulo, unidad)
        if campo == "supervivencia_porcentaje":
            eje.set_ylim(0, 105)
    leyenda = figura.axes[-1]
    leyenda.axis("off")
    elementos, etiquetas = figura.axes[0].get_legend_handles_labels()
    leyenda.legend(elementos, etiquetas, loc="center", title="Algoritmo", frameon=False)
    figura.suptitle("Validación · Métricas agrícolas por configuración")
    _guardar_png(figura, directorio / "validacion_metricas.png")


def _comparar(
    eje: Axes, resumenes: Sequence[ResumenValidacion], campo: str, titulo: str, unidad: str
) -> None:
    identificadores = sorted({fila.identificador for fila in resumenes})
    valores = {(fila.algoritmo, fila.identificador): getattr(fila, campo) for fila in resumenes}
    posiciones = np.arange(len(identificadores))
    for algoritmo, color, desplazamiento in zip(ALGORITMOS, _COLORES, (-0.18, 0.18)):
        eje.bar(posiciones + desplazamiento, [valores[algoritmo, clave] for clave in identificadores],
                width=0.36, color=color, label=_NOMBRES[algoritmo])
    eje.set(title=titulo, xlabel="Configuración", ylabel=unidad)
    eje.set_xticks(posiciones, identificadores)
    eje.set_axisbelow(True)
    eje.grid(axis="y", alpha=0.2)


def _guardar_png(figura: Figure, ruta: Path) -> None:
    figura.set_dpi(150)
    FigureCanvasAgg(figura).print_png(ruta)
