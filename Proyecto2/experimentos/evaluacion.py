"""Validación sin exploración ni aprendizaje en semillas reservadas."""

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import mean

from entorno import Simulador

from .configuraciones import SEMILLAS_VALIDACION
from .entrenamiento import Algoritmo, ResultadoEntrenamiento


@dataclass(frozen=True, slots=True)
class RegistroValidacion:
    algoritmo: Algoritmo
    identificador: str
    semilla_climatica: int
    recompensa_total: float
    crecimiento_final: float
    salud_final: int
    agua_acumulada: int
    supervivencia: bool
    dias_humedad_optima: int
    dias_ejecutados: int


@dataclass(frozen=True, slots=True)
class ResumenValidacion:
    algoritmo: Algoritmo
    identificador: str
    temporadas: int
    recompensa_promedio: float
    crecimiento_promedio: float
    salud_promedio: float
    agua_promedio: float
    supervivencia_porcentaje: float
    dias_optimos_promedio: float
    dias_ejecutados_promedio: float


def validar_configuracion(entrenamiento: ResultadoEntrenamiento) -> tuple[RegistroValidacion, ...]:
    configuracion = entrenamiento.configuracion
    agente = entrenamiento.agente
    registros = []
    for semilla in SEMILLAS_VALIDACION:
        simulador = Simulador(semilla)
        estado = simulador.estado
        while not estado.terminado:
            accion = agente.seleccionar_accion(estado, entrenamiento=False)
            estado = simulador.paso(accion).estado
        registros.append(RegistroValidacion(
            configuracion.algoritmo,
            configuracion.identificador,
            semilla,
            estado.recompensa_acumulada,
            estado.crecimiento,
            estado.salud,
            estado.agua_acumulada,
            estado.salud > 0,
            estado.dias_humedad_optima,
            estado.dia,
        ))
    return tuple(registros)


def resumir_validacion(registros: Sequence[RegistroValidacion]) -> ResumenValidacion:
    """Da el mismo peso a todas las temporadas, incluso si terminan antes del día 90."""
    if not registros:
        raise ValueError("No hay temporadas de validación.")
    primero = registros[0]
    clave = (primero.algoritmo, primero.identificador)
    if any((registro.algoritmo, registro.identificador) != clave for registro in registros):
        raise ValueError("El resumen requiere registros de una sola configuración.")
    return ResumenValidacion(
        *clave,
        len(registros),
        mean(registro.recompensa_total for registro in registros),
        mean(registro.crecimiento_final for registro in registros),
        mean(registro.salud_final for registro in registros),
        mean(registro.agua_acumulada for registro in registros),
        100 * sum(registro.supervivencia for registro in registros) / len(registros),
        mean(registro.dias_humedad_optima for registro in registros),
        mean(registro.dias_ejecutados for registro in registros),
    )


def seleccionar_configuraciones(
    resumenes: Sequence[ResumenValidacion],
) -> dict[Algoritmo, ResumenValidacion]:
    """Maximiza recompensa media; en empate exacto gana el menor identificador."""
    seleccion: dict[Algoritmo, ResumenValidacion] = {}
    for resumen in sorted(resumenes, key=lambda fila: (-fila.recompensa_promedio, fila.identificador)):
        seleccion.setdefault(resumen.algoritmo, resumen)
    return seleccion
