"""Intercambio local de políticas tabulares mediante JSON versionado."""

import json
from dataclasses import asdict, dataclass, fields
from math import prod
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Final

import numpy as np

from entorno import DIMENSIONES_ESTADO_ACCION
from experimentos import ConfiguracionEntrenamiento, Hiperparametros, ResultadoEntrenamiento
from experimentos.entrenamiento import AgenteEntrenable

_FORMATO: Final = "agromind-tabular"
_VERSION: Final = 1
_ESQUEMA: Final = {
    "identificador": "agromind-seccion-e-v1",
    "ejes": ["fase", "nivel_humedad", "clima", "nivel_salud", "accion"],
    "orden": "C",
}


@dataclass(frozen=True, slots=True)
class ModeloEntrenado:
    configuracion: ConfiguracionEntrenamiento
    agente: AgenteEntrenable


def guardar_modelo(ruta: str | Path, resultado: ResultadoEntrenamiento | ModeloEntrenado) -> None:
    """Guarda los 960 valores en orden C, sin guardar el generador aleatorio."""
    destino = Path(ruta)
    configuracion = resultado.configuracion
    agente = resultado.agente
    documento = {
        "formato": _FORMATO,
        "version": _VERSION,
        "algoritmo": configuracion.algoritmo,
        "identificador": configuracion.identificador,
        "hiperparametros": asdict(configuracion.hiperparametros),
        "semilla_entrenamiento": configuracion.semilla_agente,
        "episodios_entrenados": configuracion.episodios,
        "epsilon_final": float(agente.epsilon),
        "esquema_discretizacion": _ESQUEMA,
        "dimensiones": list(agente.tabla_q.shape),
        "valores_q": agente.tabla_q.ravel().tolist(),
    }
    _validar_tabla(documento["dimensiones"], documento["valores_q"])
    # Escribir en el mismo directorio permite sustituir el destino solo al terminar.
    temporal = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destino.parent, delete=False
        ) as archivo:
            temporal = Path(archivo.name)
            json.dump(documento, archivo, ensure_ascii=False, allow_nan=False, indent=2)
            archivo.write("\n")
        temporal.replace(destino)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def cargar_modelo(ruta: str | Path) -> ModeloEntrenado:
    """Restaura la política; usar entrenamiento=False para evaluar sin exploración."""
    try:
        documento = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (UnicodeError, ValueError) as error:
        raise ValueError("El archivo no contiene un modelo JSON válido.") from error
    if not isinstance(documento, dict) or documento.get("formato") != _FORMATO:
        raise ValueError("Formato de modelo incompatible.")
    version = documento.get("version")
    if type(version) is not int or version != _VERSION:
        raise ValueError("Versión de modelo incompatible.")
    if documento.get("esquema_discretizacion") != _ESQUEMA:
        raise ValueError("Esquema de discretización incompatible.")

    hiperparametros = documento.get("hiperparametros")
    if not isinstance(hiperparametros, dict) or hiperparametros.keys() != {
        campo.name for campo in fields(Hiperparametros)
    }:
        raise ValueError("Hiperparámetros incompletos o incompatibles.")
    configuracion = ConfiguracionEntrenamiento(
        algoritmo=documento.get("algoritmo"),
        identificador=documento.get("identificador"),
        episodios=documento.get("episodios_entrenados"),
        semilla_agente=documento.get("semilla_entrenamiento"),
        hiperparametros=Hiperparametros(**hiperparametros),
    )
    agente = configuracion.crear_agente()
    epsilon = documento.get("epsilon_final")
    if type(epsilon) not in (int, float) or not (
        agente.epsilon_minimo <= epsilon <= configuracion.hiperparametros.epsilon_inicial
    ):
        raise ValueError("Epsilon final inválido.")
    agente.tabla_q[:] = _validar_tabla(documento.get("dimensiones"), documento.get("valores_q"))
    agente.epsilon = epsilon
    return ModeloEntrenado(configuracion, agente)


def _validar_tabla(dimensiones: object, valores: object) -> np.ndarray:
    if (
        not isinstance(dimensiones, list)
        or any(type(dimension) is not int for dimension in dimensiones)
        or tuple(dimensiones) != DIMENSIONES_ESTADO_ACCION
    ):
        raise ValueError("Dimensiones de tabla Q incompatibles.")
    if (
        not isinstance(valores, list)
        or len(valores) != prod(DIMENSIONES_ESTADO_ACCION)
        or any(type(valor) not in (int, float) for valor in valores)
    ):
        raise ValueError("La tabla Q debe contener 960 valores numéricos.")
    try:
        tabla = np.asarray(valores, dtype=np.float64)
    except OverflowError as error:
        raise ValueError("La tabla Q contiene valores fuera del rango numérico.") from error
    if not np.isfinite(tabla).all():
        raise ValueError("La tabla Q contiene valores no finitos.")
    return tabla.reshape(DIMENSIONES_ESTADO_ACCION)
