"""Dibujo procedural de la parcela a partir de observaciones reales."""

from io import BytesIO

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle

from entorno import Estado

CLIMAS = ("Soleado", "Nublado", "Lluvia ligera", "Lluvia fuerte")
CRECIMIENTO_MAXIMO = 180


def _mezclar(primero: str, segundo: str, proporcion: float) -> tuple[float, ...]:
    return tuple(a + (b - a) * proporcion for a, b in zip(to_rgb(primero), to_rgb(segundo)))


def dibujar_parcela(estado: Estado, riego: int) -> bytes:
    """Ilustra un corte de campo; la escala del cultivo es proporcional a su crecimiento."""
    figura = Figure(figsize=(10.8, 4.3), dpi=110, facecolor="#F3EDD9")
    eje = figura.add_axes((0, 0, 1, 1), xlim=(0, 108), ylim=(0, 43))
    eje.set_axis_off()
    cielo = ("#DFE9CD", "#C6D6CC", "#ADC5C3", "#9AB4BC")[estado.clima]
    eje.add_patch(Rectangle((0, 21), 108, 22, color=cielo))
    if estado.clima == 0:
        eje.add_patch(Circle((88, 34), 4, color="#F5CE72"))
    else:
        for x, y in ((22, 34), (77, 36), (85, 34), (31, 35)):
            eje.add_patch(Ellipse((x, y), 15, 3, color="#EEF0DF", alpha=0.85))
    eje.add_patch(Polygon(
        [(0, 21), (0, 28), (17, 33), (37, 25), (54, 31), (71, 27), (87, 31), (108, 26), (108, 21)],
        color="#8CA584",
    ))
    eje.add_patch(Polygon([(0, 18), (0, 24), (26, 27), (50, 23), (81, 26), (108, 23), (108, 18)],
                          color="#648569"))
    eje.add_patch(Rectangle((0, 0), 108, 21, color="#DBC9A5"))
    suelo = _mezclar("#B98C5E", "#674735", estado.humedad / 100)
    follaje = _mezclar("#967744", "#266044", estado.salud / 100)
    escala = (estado.crecimiento / CRECIMIENTO_MAXIMO) * 2.7 if estado.salud else 0
    for fila, (y, ancho) in enumerate(((19.5, 38), (15.5, 43), (10, 48), (3, 53))):
        grosor = 2.3 + fila * 0.75
        eje.add_patch(Polygon(
            [(54-ancho+6, y+grosor), (54+ancho-6, y+grosor), (54+ancho, y), (54-ancho, y)],
            color=suelo,
        ))
        eje.plot((55-ancho, 53+ancho), (y, y), color="#4E3B2E", alpha=0.5, lw=1.1)
        for planta in range(11):
            x = 54 + (planta - 5) * ancho / 6
            pie = y + grosor * 0.45
            alto = escala * (1 + fila * 0.30)
            if alto > 0:
                eje.plot((x, x), (pie, pie + alto), color=follaje, lw=1.3)
                for lado in (-1, 1):
                    eje.add_patch(Ellipse((x + lado * alto * 0.28, pie + alto * 0.75),
                                          alto * 0.74, alto * 0.29, angle=lado * 28, color=follaje))
            else:
                eje.add_patch(Ellipse((x, pie), 0.72, 0.38, color="#D1AB73"))
    if estado.clima >= 2:
        for indice in range(estado.clima * 12):
            x, y = (indice * 17 % 104) + 2, (indice * 13 % 26) + 13
            eje.plot((x, x - 0.65), (y, y - 1.5), color="#507E91", alpha=0.55, lw=1)
    for indice in range(riego // 5):
        eje.plot((9, 99), (1.1 + indice * 0.48,) * 2, color="#377C8B", lw=1.25)

    buffer = BytesIO()
    FigureCanvasAgg(figura).print_png(buffer)
    return buffer.getvalue()
