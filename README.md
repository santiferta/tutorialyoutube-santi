# FreshMarket Pro — Plataforma E-Commerce & Gestión NoSQL

Sistema web full-stack desarrollado con **Python, Flask y MongoDB** (`dbb_products_app`) para la evaluación final de **Bases de Datos II (SIS-221)**.

## Arquitectura Documental NoSQL (MongoDB)

El proyecto implementa los casos de uso clave donde el modelo orientado a documentos supera al modelo relacional tradicional:

1. **Catálogo y Reseñas Embebidas (`products`):**
   - Almacena cada producto con sus atributos y un arreglo anidado `reviews: []` actualizado mediante `$push`, evitando `JOIN`s entre productos y comentarios.
   - Índice compuesto en `(category, name)` para acelerar búsquedas con `$regex`.
2. **Carritos de Compra Persistentes (`carts`):**
   - Vincula los ítems seleccionados al `user_id` mediante `update_one(..., upsert=True)` e índice único (`unique=True`), manteniendo el estado entre sesiones.
3. **Órdenes de Compra (`orders`):**
   - Registra cada pedido confirmando el detalle completo de productos en un subdocumento embebido `items: []` y descontando stock atómicamente.
4. **Historial de Notificaciones (`notifications`):**
   - Colección con esquema flexible (`metadata` variable) que dispara alertas automáticas ante nuevas ventas o stock crítico (`<= 5` unidades).
5. **Reportes Analíticos Pre-agregados (`/products/analytics`):**
   - Ejecuta **Aggregation Pipelines** (`$unwind`, `$group`, `$sort`, `$sum`, `$multiply`) directamente en el motor de MongoDB.

## Ejecución Local

```bash
pip install flask pymongo
python app.py