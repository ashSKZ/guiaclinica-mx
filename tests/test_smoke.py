# Sin ninguna prueba, pytest sale con código 5 y el CI falla.
import guiaclinica


def test_paquete_importa():
    assert callable(guiaclinica.main)
