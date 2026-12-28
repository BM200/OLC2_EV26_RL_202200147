"""Gráficas PNG de la prueba final con Matplotlib y el backend Agg."""

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

if TYPE_CHECKING:
    from experimentos.prueba_final import ResumenFinal

_COLORES = ("#147D76", "#2B5C9A", "#A34D18", "#76529B", "#626B75")
_MARCADORES = ("o", "s", "^", "D", "P")


def graficar_prueba_final(salida: Path, resumenes: Sequence["ResumenFinal"]) -> None:
    figura = Figure(figsize=(15, 7), dpi=150, layout="constrained")
    ejes = figura.subplots(2, 4).flat
    metricas = (
        ("recompensa_promedio", "Recompensa total", "Puntos"),
        ("crecimiento_promedio", "Crecimiento final", "Unidades"),
        ("salud_promedio", "Salud final", "Puntos de salud"),
        ("agua_promedio", "Agua de riego", "mm"),
        ("supervivencia_porcentaje", "Supervivencia", "% de temporadas"),
        ("dias_optimos_promedio", "Humedad óptima", "Días"),
        ("dias_ejecutados_promedio", "Duración", "Días"),
    )
    for eje, (campo, titulo, unidad) in zip(ejes, metricas):
        for posicion, (fila, color) in enumerate(zip(resumenes, _COLORES)):
            eje.bar(posicion, getattr(fila, campo), color=color, label=fila.agente, width=0.65)
        eje.set(title=titulo, ylabel=unidad, xticks=[])
        eje.set_axisbelow(True)
        eje.grid(axis="y", alpha=0.2)
    leyenda = figura.axes[-1]
    leyenda.axis("off")
    elementos, etiquetas = figura.axes[0].get_legend_handles_labels()
    leyenda.legend(elementos, etiquetas, loc="center", title="Agente", frameon=False)
    figura.suptitle("Prueba final · Comparación en las mismas 100 temporadas")
    FigureCanvasAgg(figura).print_png(salida / "comparacion_agentes.png")

    figura = Figure(figsize=(8.5, 5), dpi=150, layout="constrained")
    eje = figura.subplots()
    for fila, color, marcador in zip(resumenes, _COLORES, _MARCADORES):
        eje.scatter(fila.agua_promedio, fila.crecimiento_promedio, color=color,
                    marker=marcador, s=64, label=fila.agente)
    eje.set(
        title="Prueba final · Crecimiento frente al agua de riego",
        xlabel="Agua de riego media por temporada (mm)",
        ylabel="Crecimiento final medio (unidades)",
    )
    eje.grid(alpha=0.2)
    eje.legend(title="Agente", loc="best")
    FigureCanvasAgg(figura).print_png(salida / "crecimiento_vs_agua.png")
