# Fase 3 (UD3): Modelado y Arquitectura Visual con UML — rescEU-Kit

> **Proyecto Integrador:** `rescEU-Kit` · UF2406 · Día 3 de 8
> **Herramienta:** Mermaid (admitida por la guía; GitHub la dibuja directamente). Los fuentes están en `docs/uml/*.mmd` y las imágenes exportadas en `docs/uml/*.png`.
> **Entregable del día:** diagrama de casos de uso, diagrama de clases del dominio y diagrama de secuencia del checkout.

---

## 1. Diagrama de Casos de Uso

![Casos de uso](uml/casos_de_uso.png)

**Cómo leerlo:**
- **Actores** (cajas azules): *Ciudadano*, *Administrador de Almacén* y *Coordinador de Protección Civil*, los tres de la guía.
- **«include»**: el caso base **siempre** ejecuta el incluido. *Comprar kit* siempre verifica el stock, procesa el pago y cifra los datos. *Activar Alerta Roja* siempre bloquea la venta individual de los kits médicos.
- **«extend»**: el caso extensor **añade algo opcional** al caso base. *Añadir kit recomendado* amplía *Calcular suministros*, pero calcular no obliga a comprar. *Indicar necesidades especiales* (mejora HU-09) también es opcional. *Descargar Ficha PDF* amplía *Comprar kit*.
- *Gestionar proveedores* aparece con borde discontinuo: lo propone la guía, pero no tiene ningún requisito funcional asociado, así que queda **fuera del alcance del MVP** (backlog futuro).
- Mermaid no dibuja el muñeco de los actores; se usan cajas con el estereotipo «actor».

```mermaid
flowchart LR
    %% Diagrama de casos de uso de rescEU-Kit (UD3).
    %% Mermaid no tiene muñecos de actor: los actores son las cajas azules.
    CIU["«actor»<br/><b>Ciudadano</b>"]

    subgraph PUB["Sistema rescEU-Kit · parte pública (tienda)"]
        direction TB
        UC1(["Calcular suministros 72h"])
        UC3(["Ver catálogo"])
        UC4(["Gestionar carrito"])
        UC5(["Comprar kit"])
        UC6(["Verificar stock"])
        UC7(["Procesar pago simulado"])
        UC8(["Cifrar datos personales"])
        UC2(["Añadir kit recomendado<br/>con un clic"])
        UC17(["Indicar necesidades<br/>especiales (HU-09)"])
        UC9(["Descargar Ficha de<br/>Resiliencia PDF"])
    end

    ALM["«actor»<br/><b>Administrador<br/>de Almacén</b>"]
    PC["«actor»<br/><b>Coordinador de<br/>Protección Civil</b>"]

    subgraph INT["Sistema rescEU-Kit · panel interno"]
        direction TB
        UC11(["Actualizar inventario<br/>(reponer stock)"])
        UC13(["Activar Alerta Roja"])
        UC14(["Bloquear venta individual<br/>de kits médicos"])
        UC15(["Bloquear, liberar y<br/>enviar stock"])
        UC16(["Consultar auditoría"])
        UC10(["Iniciar sesión"])
        UC12(["Gestionar proveedores<br/>(fuera del alcance del MVP)"])
    end

    CIU --- UC1
    CIU --- UC3
    CIU --- UC4
    CIU --- UC5
    UC2 -. "«extend»" .-> UC1
    UC17 -. "«extend»" .-> UC1
    UC5 -. "«include»" .-> UC6
    UC5 -. "«include»" .-> UC7
    UC5 -. "«include»" .-> UC8
    UC9 -. "«extend»" .-> UC5

    ALM --- UC11
    ALM --- UC12
    PC --- UC13
    PC --- UC15
    PC --- UC16
    UC13 -. "«include»" .-> UC14
    UC11 -. "«include»" .-> UC10
    UC13 -. "«include»" .-> UC10
    UC15 -. "«include»" .-> UC10
    UC16 -. "«include»" .-> UC10

    classDef actor fill:#e3eef3,stroke:#0b4f6c,stroke-width:2px,color:#18212b
    classDef fuera stroke-dasharray:5 5,color:#6f7886
    class CIU,ALM,PC actor
    class UC12 fuera
```

---

## 2. Diagrama de Clases del Dominio

![Clases](uml/clases.png)

**Decisiones de diseño:**
- Las clases son `dataclasses` de `app/models/` con atributos **tipados**. Las marcadas como «tabla SQLite» se guardan directamente en la base de datos.
- **Visibilidad:** `+` público y `-` privado. Los datos cifrados y el hash de la contraseña se marcan privados: nunca se muestran tal cual.
- **Multiplicidades:** un `Kit` *contiene* `1..*` `ElementoKit` (composición ◆: si se borra el kit, se borran sus elementos). Un `Pedido` tiene `1..*` `LineaPedido`. Cada `LineaPedido` apunta a exactamente `1` `Kit`.
- **`NecesidadesEspeciales`** (mejora HU-09) guarda datos de salud, así que se marca «solo en sesión»: se usa para calcular, pero nunca se guarda en SQLite (RGPD, art. 9).
- **El precio va en céntimos (`int`)** en vez de `float`: con decimales, 0.1 + 0.2 no da 0.3 y una factura podría descuadrar un céntimo.
- **`descontar_stock()` no es un método de `Kit`**, a diferencia del ejemplo de la guía. Restar el stock en memoria no protege contra dos compras a la vez. Por eso se resta en la base de datos con un único `UPDATE` dentro de una transacción (ver el diagrama de secuencia). `Kit` solo ofrece `tiene_stock()` para consultar.

```mermaid
classDiagram
    direction LR
    %% Diagrama de clases del dominio de rescEU-Kit (UD3).
    %% Las clases son dataclasses de app/models/; Pedido y LineaPedido son tablas SQLite.

    class CategoriaKit {
        <<enumeration>>
        FAMILIAR
        MEDICO
        BLACKOUT
        GO_BAG
    }
    class Kit {
        +id: int
        +sku: str
        +nombre: str
        +categoria_slug: str
        +precio_centimos: int
        +stock: int
        +stock_bloqueado: int
        +litros_agua: int
        +raciones: int
        +peso_kg: float
        +vida_util_meses: int
        +disponible() int
        +es_prioritario() bool
        +tiene_stock(cantidad: int) bool
        +precio_total_centimos(cantidad: int) int
        +estado_stock(alerta_activa: bool) str
    }
    class ElementoKit {
        +nombre_articulo: str
        +cantidad: int
        +es_critico: bool
    }
    class Hogar {
        +adultos: int
        +ninos: int
        +ancianos: int
        +bebes: int
        +mascotas: int
        +personas() int
    }
    class NecesidadesEspeciales {
        <<solo en sesión · RGPD art. 9>>
        +personas_higiene_menstrual: int
        +embarazo_lactancia: bool
        +medicacion_cronica: bool
        +equipo_medico_electrico: bool
        +movilidad_reducida: bool
        +dieta_especial: bool
        +discapacidad_sensorial: bool
        +alguna() bool
    }
    class Necesidades {
        +dias: int
        +litros_agua: int
        +kcal_totales: int
        +raciones: int
    }
    class Recomendacion {
        +sku: str
        +cantidad: int
        +motivo: str
    }
    class ResumenCarrito {
        +total_centimos() int
        +unidades() int
        +peso_kg() float
    }
    class LineaCarrito {
        +cantidad: int
        +subtotal_centimos() int
        +supera_disponible() bool
    }
    class DatosEnvio {
        +nombre: str
        +email: str
        +telefono: str
        +direccion: str
        +acepta_privacidad: bool
        +familia_numerosa: bool
    }
    class Totales {
        +subtotal: int
        +descuento: int
        +total: int
        +base_imponible: int
        +iva: int
    }
    class Pedido {
        <<tabla SQLite>>
        +codigo: str
        +creado_en: str
        +referencia_pago: str
        +dias_autonomia: int
        -nombre_cifrado: str
        -email_cifrado: str
        -telefono_cifrado: str
        -direccion_cifrada: str
    }
    class LineaPedido {
        <<tabla SQLite>>
        +cantidad: int
        +precio_unitario_centimos: int
    }
    class UsuarioPanel {
        <<tabla SQLite>>
        +usuario: str
        +rol: str
        -hash_password: str
    }
    class Auditoria {
        <<tabla SQLite>>
        +creado_en: str
        +accion: str
        +cantidad: int
    }

    Kit "1" *-- "1..*" ElementoKit : contiene
    Kit "0..*" --> "1" CategoriaKit : pertenece a
    Hogar "1" ..> "1" Necesidades : se calcula
    Hogar "1" -- "0..1" NecesidadesEspeciales : puede tener
    NecesidadesEspeciales "0..1" ..> "0..*" Recomendacion : añade
    Necesidades "1" ..> "1..*" Recomendacion : genera
    Recomendacion "0..*" --> "1" Kit : recomienda
    ResumenCarrito "1" *-- "0..*" LineaCarrito
    LineaCarrito "0..*" --> "1" Kit
    Pedido "1" *-- "1..*" LineaPedido
    LineaPedido "0..*" --> "1" Kit
    Pedido "0..*" --> "1" Hogar : para
    Pedido "1" ..> "1" DatosEnvio : guarda cifrados
    Pedido "1" ..> "1" Totales : importes
    UsuarioPanel "1" --> "0..*" Auditoria : realiza
    Auditoria "0..*" --> "0..1" Kit : afecta a
```

---

## 3. Diagrama de Secuencia del Checkout

![Secuencia del checkout](uml/secuencia_checkout.png)

**Qué muestra:** la línea temporal completa desde que el ciudadano pulsa *Confirmar pedido* hasta que descarga la Ficha de Resiliencia.

1. **Verificar disponibilidad y reservar unidades** (`descontar_stock`) se hace **en un solo paso** dentro de `BEGIN IMMEDIATE`. Así, entre comprobar y reservar no se puede colar otra compra.
2. Si falta stock **o** la pasarela rechaza el cobro, se hace **`ROLLBACK`** y el stock vuelve a como estaba (fragmentos `alt`).
3. Solo si todo va bien se cifran los datos, se guarda el pedido y se hace **`COMMIT`**.
4. La ficha PDF se genera **después**, cuando el navegador la descarga automáticamente.

**Diferencia con el ejemplo de la guía:** la guía verifica el stock, cobra y después reserva. Aquí verificar y reservar son **un único paso**, que va **antes** del cobro. Si se verificara, se cobrara y luego se reservara, otra persona podría llevarse la última unidad entre medias y el ciudadano habría pagado un kit que ya no existe. Si el cobro falla, el `ROLLBACK` devuelve las unidades reservadas.

```mermaid
sequenceDiagram
    autonumber
    %% Secuencia del checkout de rescEU-Kit (UD3): transacción ACID.
    actor C as Ciudadano
    participant V as VistaCheckout<br/>(routes/compra.py)
    participant S as PedidoService<br/>(pedido_service.py)
    participant I as KitRepository<br/>(inventario)
    participant P as PasarelaPago<br/>(pago_service.py, simulada)
    participant X as Cifrador
    participant R as PedidoRepository
    participant D as SQLite
    participant G as GuiaService<br/>(ficha PDF)

    C->>V: POST /checkout (datos de envío)
    V->>S: confirmar_pedido(carrito, datos, hogar)
    S->>S: validar_datos_envio(datos)
    S->>D: BEGIN IMMEDIATE
    opt Alerta Roja activa
        S->>S: comprobar_reglas_alerta(kits, carrito)
    end
    loop cada línea del carrito
        S->>I: descontar_stock(kit_id, cantidad)
        I->>D: UPDATE kits SET stock = stock - n<br/>WHERE stock - bloqueado >= n
        alt no hay stock suficiente
            I-->>S: False
            S->>D: ROLLBACK
            S-->>V: StockInsuficienteError
            V-->>C: "Solo quedan N unidades..."
        else stock reservado
            I-->>S: True
        end
    end
    S->>S: calcular_totales(subtotal, familia_numerosa)
    S->>P: procesar_cobro(total)
    alt cobro rechazado
        P-->>S: PagoRechazadoError
        S->>D: ROLLBACK
        S-->>V: error de pago
        V-->>C: "No se ha podido procesar el pago"
    else cobro aceptado
        P-->>S: referencia SIM-XXXX
    end
    S->>X: cifrar(nombre, email, teléfono, dirección)
    X-->>S: datos cifrados
    S->>R: insertar_pedido() e insertar_linea()
    R->>D: INSERT pedidos / lineas_pedido
    S->>D: COMMIT
    S-->>V: código RK-XXXXXXXX
    V-->>C: 302 → página "Pedido confirmado"
    C->>V: GET /pedido/RK-XXXXXXXX/guia.pdf (automático a los 2 s)
    V->>G: construir_guia(pedido, líneas, hogar, días)
    G-->>V: PDF
    V-->>C: descarga de la Ficha de Resiliencia
```
