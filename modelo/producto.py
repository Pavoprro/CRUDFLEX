import reflex as rx

class Producto(rx.Model, table=False):
    id_producto: int = 0
    clave: str = ''
    descripcion: str = '' 
    existencia: int = 0
    precio: float = 0