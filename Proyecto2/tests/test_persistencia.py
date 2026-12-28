import json
from itertools import product
from pathlib import Path

import numpy as np
import pytest

from entorno import Estado
from experimentos import ConfiguracionEntrenamiento, entrenar
from servicios import cargar_modelo, guardar_modelo


@pytest.mark.parametrize("algoritmo", ["q_learning", "sarsa"])
def test_guardar_y_cargar_conserva_tabla_y_decisiones(algoritmo: str, tmp_path: Path) -> None:
    configuracion = ConfiguracionEntrenamiento(algoritmo, "piloto", 3, 147)
    resultado = entrenar(configuracion)
    ruta = tmp_path / "modelo.json"
    guardar_modelo(ruta, resultado)
    modelo = cargar_modelo(ruta)
    assert modelo.configuracion == configuracion
    assert type(modelo.agente) is type(resultado.agente)
    assert modelo.agente.epsilon == resultado.agente.epsilon
    np.testing.assert_array_equal(modelo.agente.tabla_q, resultado.agente.tabla_q)

    documento = json.loads(ruta.read_text(encoding="utf-8"))
    assert documento["version"] == 1
    assert documento["semilla_entrenamiento"] == 147
    assert documento["episodios_entrenados"] == 3
    assert documento["dimensiones"] == [3, 5, 4, 4, 4]
    assert len(documento["valores_q"]) == 960
    for dia, humedad, clima, salud in product(
        (1, 31, 61), (0, 30, 45, 76, 86), range(4), (1, 25, 50, 70)
    ):
        estado = Estado(dia=dia, clima=clima, humedad=humedad, salud=salud)
        assert modelo.agente.seleccionar_accion(
            estado, entrenamiento=False
        ) == resultado.agente.seleccionar_accion(estado, entrenamiento=False)


@pytest.fixture
def ruta_modelo(tmp_path: Path) -> Path:
    ruta = tmp_path / "modelo.json"
    guardar_modelo(ruta, entrenar(ConfiguracionEntrenamiento("sarsa", "piloto", 1)))
    return ruta


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("formato", "otro"),
        ("version", 99),
        ("version", True),
        ("algoritmo", "aleatorio"),
        ("esquema_discretizacion", {}),
        ("dimensiones", [4, 5, 4, 4, 4]),
        ("dimensiones", [3.0, 5, 4, 4, 4]),
        ("valores_q", [0] * 959),
        ("valores_q", [0] * 959 + [float("nan")]),
        ("valores_q", [0] * 959 + [float("inf")]),
        ("valores_q", [0] * 959 + ["1"]),
        ("valores_q", [0] * 959 + [True]),
        ("hiperparametros", {"gamma": 0.95}),
        ("epsilon_final", -1),
        ("episodios_entrenados", 100001),
        ("semilla_entrenamiento", None),
    ],
)
def test_rechaza_modelos_incompatibles(ruta_modelo: Path, campo: str, valor: object) -> None:
    documento = json.loads(ruta_modelo.read_text(encoding="utf-8"))
    documento[campo] = valor
    ruta_modelo.write_text(json.dumps(documento), encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_modelo(ruta_modelo)


def test_rechaza_hiperparametro_fuera_del_rango(ruta_modelo: Path) -> None:
    documento = json.loads(ruta_modelo.read_text(encoding="utf-8"))
    documento["hiperparametros"]["alpha"] = 0
    ruta_modelo.write_text(json.dumps(documento), encoding="utf-8")
    with pytest.raises(ValueError, match="alpha"):
        cargar_modelo(ruta_modelo)


def test_rechaza_json_incompleto(tmp_path: Path) -> None:
    ruta = tmp_path / "incompleto.json"
    ruta.write_text('{"formato":', encoding="utf-8")
    with pytest.raises(ValueError, match="JSON"):
        cargar_modelo(ruta)
