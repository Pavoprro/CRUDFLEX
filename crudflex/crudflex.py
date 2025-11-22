import reflex as rx
import asyncio
from util.notify import notify_component 
from modelo.producto import Producto
from modelo.productodao import ProductoDAO

class CrudState(rx.State):
    productos: list[Producto] = []  
    data: dict
    estatus: str = ""

    clave_modificar: str = ""
    descripcion_modificar: str = ""
    existencia_modificar: str = ""
    precio_modificar: str = ""

    dialogo_modificar_abierto: bool = False
    producto_seleccionado: str = ""

    @rx.event(background=True)
    async def get_all_productos(self): 
        try:
            # Crear instancia del DAO
            dao = ProductoDAO()
            
            # Obtener datos de la base de datos
            filas = dao.listarProductos()
            
            # Convertir filas de la BD -> Producto
            productos = []
            for fila in filas:
                producto = Producto(
                    clave=fila[1],        # Asumiendo que fila[1] es la clave
                    descripcion=fila[2],  # Asumiendo que fila[2] es la descripción
                    existencia=fila[3],   # Asumiendo que fila[3] es la existencia
                    precio=float(fila[4]) # Asumiendo que fila[4] es el precio
                )
                productos.append(producto)
            
            # Actualizar el estado
            async with self:
                self.productos = productos
                self.estatus = f"✅ Se cargaron {len(productos)} productos desde la BD"
                
        except Exception as e:
            async with self:
                self.estatus = f"❌ Error al cargar productos: {str(e)}"
                self.productos = []

    async def handleNotify(self):
        print("Dentro de manejador...")
        async with self:
            await asyncio.sleep(3)
            self.estatus = ""
            print("Tiempo de mensaje transcurrido")
    

    @rx.event(background=True)
    async def crear_producto(self, data: dict):
        try:
            async with self:
                print('Agregando producto a la BD...')
                print("Datos recibidos:", data)
                
                # Crear DAO y guardar en BD
                dao = ProductoDAO()
                dao.producto = Producto(
                    clave=data["clave"],
                    descripcion=data["descripcion"],
                    existencia=int(data["existencia"]),
                    precio=float(data["precio"])
                )
                dao.guardarProducto()
                
                self.estatus = "✅ Producto registrado correctamente"
                
        except Exception as e:
            async with self:
                self.estatus = f"❌ Error al registrar producto: {str(e)}"
        
        # Primero refrescar la tabla, luego el notify
        yield CrudState.get_all_productos
        yield CrudState.handleNotify

    @rx.event(background=True)
    async def modificar_producto(self, data:dict):
        async with self:
            print('Modificando producto a la BD...')
            print('Datos recibidos:',data)




            self.estatus = "Producto modificado"
        await self.handleNotify()


    @rx.event(background=True)
    async def eliminar_producto(self, clave: str):
        try:
            async with self:
                print('Eliminando producto de la BD...')
                print('Datos recibidos:', clave)
                
                # Validar que la clave no esté vacía
                if not clave or not clave.strip():
                    self.estatus = "❌ La clave no puede estar vacía"
                    return
                
                # Crear DAO y eliminar de la BD
                dao = ProductoDAO()
                dao.producto = Producto(clave=clave.strip())
                dao.eliminarProducto()
                
                self.estatus = f"✅ Producto {clave} eliminado correctamente"
                
        except Exception as e:
            async with self:
                self.estatus = f"❌ Error al eliminar producto: {str(e)}"
        
        # Refrescar la lista y manejar notificación
        yield CrudState.get_all_productos
        yield CrudState.handleNotify

    @rx.event(background=True)
    async def cargar_datos_para_modificar(self, clave: str):
        try:
            async with self:
                print(f'Cargando datos del producto {clave} para modificar...')
                self.producto_seleccionado = clave  # Guardar qué producto estamos modificando
                
                # Buscar producto en la BD
                dao = ProductoDAO()
                dao.producto = Producto(clave=clave.strip())
                datos = dao.buscarProducto()
                
                if len(datos) == 0:
                    self.estatus = "❌ Producto no encontrado"
                    self.dialogo_modificar_abierto = False
                else:
                    # Cargar datos en los estados de modificar
                    producto = datos[0]
                    self.clave_modificar = producto[1]
                    self.descripcion_modificar = producto[2]
                    self.existencia_modificar = str(producto[3])
                    self.precio_modificar = str(producto[4])
                    self.estatus = "✅ Producto cargado para modificar"
                    self.dialogo_modificar_abierto = True  # Abrir diálogo después de cargar
                    
        except Exception as e:
            async with self:
                self.estatus = f"❌ Error al cargar producto: {str(e)}"
                self.dialogo_modificar_abierto = False

    @rx.event(background=True)
    async def modificar_producto(self, data: dict):
        try:
            async with self:
                print('Modificando producto en la BD...')
                print('Datos recibidos:', data)
                
                # Crear DAO y actualizar en BD
                dao = ProductoDAO()
                dao.producto = Producto(
                    clave=data["clave"],
                    descripcion=data["descripcion"],
                    existencia=int(data["existencia"]),
                    precio=float(data["precio"])
                )
                dao.actualizarProducto()
                
                self.estatus = f"✅ Producto {data['clave']} modificado correctamente"
                
        except Exception as e:
            async with self:
                self.estatus = f"❌ Error al modificar producto: {str(e)}"
        
        yield CrudState.get_all_productos
        yield CrudState.handleNotify

def index() -> rx.Component:
    # Welcome Page (Index)
    return rx.center(
        rx.button(
            "Ir a Catálogo de productos",
            on_click=ir_a_otra_pagina
        )
    )

def ir_a_otra_pagina():
    return rx.redirect("/crud")


@rx.page(route='/crud',title='CRUD',on_load=CrudState.get_all_productos)
def crud() -> rx.Component:
    return rx.flex(
        rx.center(
        rx.heading('Productos',align='center'),
        rx.hstack( 
            crear_dialogo_nuevo_producto(),
            justify='center',
            style={'margin-top':'30px'}
        ),
        tabla_productos(CrudState.productos),
        rx.cond(
              CrudState.estatus != "",
              notify_component(CrudState.estatus,'shield-alert','yellow')  
        ),
        direction='column',
        style={"width":"60vw","margin":"auto"}
        )
    )

def tabla_productos(lista_productos: list[Producto])->rx.Component:
    return rx.table.root(
        rx.table.header(
            rx.table.row(
                rx.table.column_header_cell('Clave'),
                rx.table.column_header_cell('Descripción'),
                rx.table.column_header_cell('Existencia'),
                rx.table.column_header_cell('Precio'),
                rx.table.column_header_cell('Acción'),
            )
        ),
        rx.table.body(
            rx.foreach(lista_productos,fila_tabla)
        )
    )

def fila_tabla(producto: Producto) -> rx.Component:
    return rx.table.row(
        rx.table.cell(producto.clave),
        rx.table.cell(producto.descripcion),
        rx.table.cell(producto.existencia),
        rx.table.cell(producto.precio),
        rx.table.cell(rx.hstack(
            crear_dialogo_modificar_producto(producto.clave),
            crear_dialogo_eliminar_producto(producto.clave),
        )
       )
    )


#Creación de un cuadro de diálogo
def crear_dialogo_nuevo_producto() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.trigger(rx.button('Crear producto')),
        rx.dialog.content(
            rx.flex(
                rx.dialog.title('Crear producto'),
                formulario_crear_producto(),
                justify='center',
                align='center',
                direction='column',
            ),
            rx.flex(
                rx.dialog.close(rx.button('Cancelar',color_scheme='gray',variant='soft')
                ),
                spacing='3',
                margin_top='16px',
                justify='end',
            ),
            style={'width':'300px'}
        ),
     )

def crear_dialogo_modificar_producto(clave: str) -> rx.Component:
    return rx.dialog.root(
        rx.dialog.trigger(
            rx.button(
                rx.icon('pencil'),
                on_click=lambda: CrudState.cargar_datos_para_modificar(clave)
            )
        ),
        rx.dialog.content(
            rx.flex(
                rx.dialog.title(f'Modificar producto: {clave}'),
                formulario_modificar_producto(),
                justify='center',
                align='center',
                direction='column',
            ),
            rx.flex(
                rx.dialog.close(
                    rx.button(
                        'Cancelar', 
                        color_scheme='gray', 
                        variant='soft',
                        on_click=lambda: CrudState.set_dialogo_modificar_abierto(False)
                    )
                ),
                spacing='3',
                margin_top='16px',
                justify='end',
            ),
            style={'width': '300px'}
        ),
        open=CrudState.dialogo_modificar_abierto,
        on_open_change=CrudState.set_dialogo_modificar_abierto
    )


def formulario_crear_producto() -> rx.Component:
        return rx.form(
            rx.vstack(
                rx.input(placeholder='Clave',name='clave'),
                rx.input(placeholder='Descripción',name='descripcion'),
                rx.input(placeholder='Existencia',name='existencia'),
                rx.input(placeholder='Precio',name='precio'),
                rx.dialog.close(rx.button('Guardar',type='submit')
            ),
          ),on_submit=CrudState.crear_producto,
        )

def formulario_modificar_producto() -> rx.Component:
        return rx.form(
            rx.vstack(
                rx.input(placeholder='Clave',name='clave'),
                rx.input(placeholder='Descripción',name='descripcion'),
                rx.input(placeholder='Existencia',name='existencia'),
                rx.input(placeholder='Precio',name='precio'),
                rx.dialog.close(rx.button('Modificar',type='submit')
            ),
          ),on_submit=CrudState.modificar_producto,
        )

def formulario_modificar_producto() -> rx.Component:
    return rx.form(
        rx.vstack(
            rx.input(
                placeholder="Clave",
                name="clave",
                default_value=CrudState.clave_modificar,  # ✅ SOLUCIÓN
                is_read_only=True
            ),
            rx.input(
                placeholder="Descripción",
                name="descripcion", 
                default_value=CrudState.descripcion_modificar  # ✅ SOLUCIÓN
            ),
            rx.input(
                placeholder="Existencia",
                name="existencia",
                type="number",
                default_value=CrudState.existencia_modificar  # ✅ SOLUCIÓN
            ),
            rx.input(
                placeholder="Precio",
                name="precio",
                type="number",
                step="0.01",
                default_value=CrudState.precio_modificar  # ✅ SOLUCIÓN
            ),
            rx.dialog.close(
                rx.button("Guardar Cambios", type="submit")
            ),
            spacing="3"
        ),
        on_submit=CrudState.modificar_producto,
        reset_on_submit=False
    )

def crear_dialogo_eliminar_producto(clave: str) -> rx.Component:
    return rx.dialog.root(
        rx.dialog.trigger(rx.button(rx.icon('trash-2'),color_scheme='red')),
        rx.dialog.content(
            rx.flex(
                rx.dialog.title('Eliminar producto'),
                rx.dialog.description("El producto será eliminado ¿Desea continuar?"),
                justify='center',
                align='center',
                direction='column',
            ),
            rx.flex(
                rx.dialog.close(rx.button('Cancelar',color_scheme='gray',variant='soft')
                ),
                rx.dialog.close(rx.button('Confirmar',
                                          on_click=CrudState.eliminar_producto(clave),
                                          color_scheme='gray',variant='soft'),
                ),
                spacing='3',
                margin_top='16px',
                justify='end',
            ),
            style={'width':'300px'}
        ),
     )


app = rx.App()
app.add_page(index)