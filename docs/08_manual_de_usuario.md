# Manual de usuario — rescEU-Kit

> UF2406 · Día 8 de 8. Guía de uso para las tres personas que usan la plataforma.

## 1. Ciudadano

### Calcular lo que necesita tu hogar
1. Pulsa **Calculadora** en el menú (o "Calcula tu kit en 30 segundos" en la portada).
2. Indica cuántos adultos, niños, personas mayores, bebés y mascotas viven en casa. Puedes escribir el número o usar los botones **−** y **+**.
3. Elige los **días de autonomía** (3 por defecto = 72 horas; de 1 a 14).
4. Si en casa alguien necesita algo especial, abre **"¿Alguien en casa necesita algo especial?"** e indícalo: personas que usan productos de higiene menstrual, equipo médico eléctrico, medicación diaria, movilidad reducida, embarazo o lactancia, dieta especial o discapacidad visual o auditiva. Es opcional y **no se guarda**.
5. Mientras cambias los números, el recuadro de **cálculo instantáneo** muestra los litros de agua y las kcal.
6. Pulsa **Calcular mis necesidades** para ver el **kit recomendado** con su precio y los **consejos para tu hogar**.
7. Pulsa **Añadir todo el kit al carrito**. Si quieres una copia en papel, pulsa **Imprimir esta lista**.

### Comprar
1. En **Catálogo**, filtra por tipo de kit y pulsa **Qué incluye** para ver el contenido.
2. Elige la cantidad y pulsa **Añadir**.
3. En **Carrito** puedes cambiar cantidades (0 elimina la línea) y ver el peso total.
4. Pulsa **Continuar con el pedido**, rellena tus datos y, si tienes título de familia numerosa, marca la casilla (15 % de descuento).
5. Pulsa **Confirmar pedido**. El botón cambia a "Procesando tu pedido…" y no se puede pulsar otra vez. Aunque la conexión falle y vuelvas a enviar, **solo se registra un pedido**. El pago es **simulado**: no se cobra nada.
   - Si un dato está mal escrito, la web te avisa en cuanto sales del campo, con un ejemplo de cómo escribirlo.
   - ¿Te lo has pensado mejor? **Cancelar y volver al catálogo** no borra tu carrito.
6. La **Guía de resiliencia familiar** en PDF se descarga sola a los 2 segundos. Si no empieza, pulsa **Descargar la guía (PDF)**. Guárdala en el móvil e imprímela.

### Accesibilidad
- **Texto grande:** botón **A+ Texto grande** de la cabecera. Aumenta el tamaño de toda la web y se recuerda.
- **Alto contraste:** botón de la cabecera. Cambia la página al instante a negro, blanco y amarillo y se recuerda para la próxima visita.
- **Modo oscuro:** automático si tu móvil u ordenador lo usa.
- **Teclado:** `Tab` avanza, `Mayús + Tab` retrocede e `Intro` activa. El primer `Tab` muestra "Saltar al contenido principal".

- **Batería baja:** si tu móvil está por debajo del 10 % y no carga, la web te propone el modo emergencia (alto contraste), que se lee mejor y gasta menos.
- **Ayuda:** en el menú, **Ayuda** explica qué hacer en las primeras 72 horas y responde a las dudas más comunes.

### Versión de escritorio
Ejecuta `python app_gui_resceu.py`. Escribe cuántas personas sois, pulsa **Intro** y verás el agua, la comida y los kits recomendados. **Modo emergencia** cambia a negro y amarillo.

### Durante una Alerta Roja
Una banda roja en todas las páginas indica la zona afectada. Los **kits médicos** se reservan para Protección Civil y no se pueden comprar. Del resto, cada hogar puede comprar como máximo **2 unidades de cada kit**. Ante un peligro inmediato, llama al **112**.

## 2. Coordinador de Protección Civil

1. En el pie de página, pulsa **Acceso personal autorizado** y entra con el usuario `proteccion_civil`.
2. **Alerta Roja:** escribe la zona afectada y pulsa **Activar Alerta Roja**. Para terminarla, pulsa **Desactivar Alerta Roja**.
3. **Inventario estratégico:** escribe un número de unidades en la fila del kit y pulsa:
   - **Bloquear**: reserva unidades libres para Protección Civil.
   - **Liberar**: devuelve unidades reservadas a la venta.
   - **Enviar**: registra que las unidades reservadas han salido hacia la zona afectada.
4. La tabla **Últimas acciones (auditoría)** muestra quién hizo cada operación y cuándo.

## 3. Administrador de Almacén

1. Entra con el usuario `almacen`.
2. En el inventario, escribe las unidades recibidas del proveedor y pulsa **Reponer**.
3. Este rol no puede activar la Alerta Roja ni bloquear stock. Si lo intenta, aparece "Tu perfil no tiene permiso para hacer esta operación".

## 4. Problemas frecuentes

| Problema | Solución |
| :--- | :--- |
| "Faltan variables de entorno" al arrancar | Ejecuta `python scripts/generar_env.py`. |
| "La base de datos es de una versión anterior" | Borra `resceu_kit.db` y vuelve a arrancar. |
| "Tu pedido ya se había registrado" | Has enviado el mismo pedido dos veces. Solo cuenta una y no se cobra dos veces. |
| "No module named tkinter" | En Linux: `sudo apt install python3-tk`. En Windows, reinstala Python marcando "tcl/tk". |
| "El formulario ha caducado" | Recarga la página y vuelve a enviar el formulario. |
| He olvidado la contraseña del panel | Borra `.env` y `resceu_kit.db` y repite la instalación (se pierden los pedidos de prueba). |
