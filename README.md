# lawparanoia
Asegúrate de que los artículos legales que citan dicen lo que crees que dicen. Revisión semiautomática de citación de artículos en escritos procesales (formato docx).

**LAWPARANOIA** es una herramienta de revisión semiautomática de documentos jurídicos en formato **DOCX**, orientada a detectar referencias a artículos legales y contrastarlas directamente con su contenido oficial publicado en el **BOE**.

No interpreta ni valida jurídicamente. Expone el texto normativo real para revisión humana.

![Vista del resultado de LAWPARANOIA](captura.png)

---

## Uso

`python3 lawparanoia.py "DEMANDA.docx"`

Se generará un archivo HTML con los resultados del procesamiento. Es necesario estar conectado a internet en el proceso.

## Qué hace

- Convierte un **.docx** a HTML conservando estructura básica.
- Detecta referencias legales como:
  - `art. 24 CE`
  - `artículo 256.1 LEC`
  - `articulo 9 LOPD`
- Localiza la norma correspondiente en el **BOE**.
- Inserta, tras cada referencia:
  - Un bloque desplegable con el texto oficial del artículo (si existe).
  - Enlace a la norma BOE.
  - Controles manuales de revisión (para marcar si la referencia es válida o no).
- Genera un **HTML interactivo** listo para navegador.

---

## Controles de revisión

Cada bloque BOE incluye:

- **Válida** → marca visual verde.
- **Inválida** → marca visual roja.

El estado es **puramente visual** y no altera el documento original.

---

## Qué NO hace

- No interpreta el contenido jurídico.
- No decide si una cita es correcta.
- No sustituye criterio profesional.
- No modifica el DOCX original.
- No genera informes.

Lo que este script hace es analizar tu escrito en formato DOCX, asignar el texto de los artículos citados y permitirte visualmente comprobar si la cita es correcta. No es IA, esto es pura inteligencia natural.

---

## Requisitos

- Python 3.10+
- Dependencias:
  ```bash
  pip install mammoth beautifulsoup4 lxml

  


## Licencia

CC 3.0 BY
