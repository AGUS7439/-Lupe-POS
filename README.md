# Lupe POS — Sistema de Gestión Comercial
Aplicación académica para La tiendita de Doña Lupe. Flask, SQLite, HTML, CSS y JavaScript. Interfaz adaptable, modo claro/oscuro y exportación PDF/CSV. Moneda MXN.

## Instalación
Requisitos: Python 3.10 o superior, terminal y conexión a internet para instalar dependencias. Descomprime el ZIP y abre la terminal en la carpeta Lupe_POS.

**macOS/Linux**
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

**Windows PowerShell**
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Visita http://127.0.0.1:5000 en el navegador. La primera vez crea tu usuario y contraseña de al menos 10 caracteres. No existe una contraseña predeterminada. El servidor se utiliza de manera local; no publicar directamente en internet. Para probar desde otro dispositivo en una red privada, usar `python -m flask --app app:create_app run --host=0.0.0.0` y entrar desde el teléfono a la IP local de la computadora, puerto 5000. Evitar redes públicas: HTTP no cifra las credenciales. Para despliegue real usar WSGI, HTTPS (HTTPS=1), limitación de intentos y copias de seguridad.

## Uso
1. Productos: alta, edición, retiro del catálogo y búsqueda. Precio en pesos, existencias enteras y mínimo de alerta.
2. Clientes: alta, deuda manual y abonos. El saldo nunca puede quedar negativo.
3. Punto de venta: agregar uno o varios productos, elegir efectivo o fiado y confirmar. En fiado se requiere un cliente registrado. El inventario se descuenta y la deuda se registra en la misma transacción.
4. Inicio: total, operaciones, saldo pendiente, inventario bajo y productos más vendidos. El mínimo es inclusivo (existencia <= mínimo).
5. Proveedores: alta, cuentas con fecha límite, estado y pago completo.
6. Reportes: consultar por fecha y descargar CSV o PDF. Total vendido incluye efectivo y fiado; no incluye abonos ni deudas manuales. Se distinguen ambos métodos en pantalla.
7. Tema: alterna claro/oscuro.

## Persistencia
La base SQLite se crea en instance/lupe.sqlite y conserva los datos aunque cierres el navegador o reinicies el servidor. Los importes se almacenan en centavos enteros. El retiro de productos es lógico para conservar las ventas históricas. Para respaldar, detener la aplicación y copiar toda la carpeta instance/ a un medio seguro. No compartir secret.key ni la base con datos reales.

## Pruebas
Con el entorno virtual activo: `python -m unittest -v`. Usan una SQLite temporal, nunca la base de producción. Resultados reales en docs/resultados_pruebas.txt. Pruebas visuales manuales pendientes de realizar en los dispositivos del equipo: abrir a 390 px y a escritorio, agregar dos productos, verificar total dinámico y alternar tema.

## Entrega escolar
- docs/diagrama.svg: modelo relacional.
- docs/bocetos.svg: pantallas propuestas.
- docs/organizacion.md: tablero editable y reparto sugerido.
- docs/decision.md: imprevisto de proveedores.
- docs/demo.md: guion de 8 minutos y reflexión.
- docs/resultados_pruebas.txt: ejecución automatizada.

## Git (actividad del equipo)
No se fabricó historial ni se asignaron contribuciones ficticias. Crear repositorio propio, agregar los archivos y hacer commits reales. Cada integrante debe crear y trabajar en su rama. Ejemplo:
```sh
git init
git add .
git commit -m "Incorpora base inicial de Lupe POS"
git branch -M main
git switch -c integrante-nombre/modulo
```
Los integrantes deben realizar sus propios cambios, pruebas y commits; integrar mediante revisiones. Crear repositorio remoto en GitHub y añadir la URL que efectivamente les corresponda con git remote add origin URL_REAL. No subir instance/.

## Actualizar desde Lupe POS 1.0 (sin perder registros)
1. Detén el servidor anterior con Control+C.
2. Haz una copia de seguridad de la carpeta instance original.
3. Descomprime Lupe_POS_PRO.zip en una carpeta nueva.
4. Copia la carpeta instance completa de la versión original a Lupe_POS_PRO; no copies una base vacía encima de tus datos.
5. Sigue la instalación anterior en la carpeta nueva y ejecuta python app.py.
6. Inicia sesión con tu cuenta anterior. La migración agrega SKU, categoría y costo a productos existentes sin borrar su nombre, precio o stock. Completa esos campos cuando edites cada artículo.
El costo de productos anteriores comienza en cero hasta capturarlo. El indicador de valor de inventario se calcula al precio de venta, no como beneficio. El cálculo de cambio en caja es informativo y opcional. El lector de códigos funciona si emula teclado y envía Enter.

## Modo demostración (versión 3)
Ejecuta `python demo.py` en lugar de `python app.py`. La primera vez carga automáticamente una base de demostración independiente y te pide crear una cuenta. Los datos son ficticios: 80 productos en 8 categorías, 12 clientes, 8 proveedores, ventas de los últimos 30 días (relativas al primer arranque), fiados, abonos y cuentas por pagar. Los reportes y gráficos se calculan a partir de esas operaciones; no se inventan cifras al mostrarlos. Los SKU DEMO no son códigos comerciales.
No se clonan tus datos anteriores ni se sobrescriben. El archivo de ejemplo se crea en instance/demo/demo.sqlite. Las operaciones hechas en la demostración se conservan y no vuelven a generarse en reinicios. `python app.py` usa la base independiente normal. Detén un servidor antes de abrir el otro (ambos usan el puerto 5000). La fecha del primer arranque determina los 30 días históricos; si haces la demo más tarde, selecciona una fecha histórica en reportes.
