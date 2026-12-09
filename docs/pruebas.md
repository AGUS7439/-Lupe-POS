# Casos automatizados
El registro de ejecución está en resultados_pruebas.txt.
| Caso | Resultado esperado |
|---|---|
| Login | Hash, rechazo de contraseña errónea y rutas privadas |
| CSRF | POST sin token rechazado |
| CRUD y búsqueda | Alta, filtro, edición, retiro lógico |
| Venta múltiple | Total correcto y reducción de dos existencias |
| Stock insuficiente | No se guarda venta ni cambia stock |
| Fiado y abono | Saldo correcto, rechazo de abono excesivo |
| Alerta y exportación | Inventario bajo visible, CSV y PDF generados |
| Proveedores | Alta, vencimiento y pago |
| Persistencia | Datos accesibles al crear otra instancia Flask |
| Validación | Precio negativo rechazado |
| Pantallas | Las seis rutas principales responden 200 |

Versión 2: pruebas adicionales para código único, búsqueda por SKU y categoría, costo y migración de base de datos anterior. Ver resultados_pruebas.txt.
