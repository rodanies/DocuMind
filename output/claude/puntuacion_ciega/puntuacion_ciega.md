# Puntuación a ciegas de los campos de texto libre

Puntúa `resumen`, `producto` y `accion` de cada elemento con el criterio de `docs/criterio_texto_libre.md` (1 / 0,5 / 0), comparando con el ground truth. No sabes de qué modelo viene cada respuesta. Apunta las notas en `puntuacion_ciega.csv`.


---

## Elemento 01

**Ticket**

> Asunto: Tablas cortadas en el informe PDF
> 
> Hola,
> 
> Cuando genero el informe mensual en PDF desde la plataforma, varias de las tablas aparecen cortadas por el margen derecho y algunos datos numéricos no se muestran completos. En pantalla se ven bien, el problema es solo al exportar.
> 
> Necesitaría que se solucionara antes de fin de mes porque este informe se lo enviamos a dirección.
> 
> Gracias,
> Laura Gimeno

**Ground truth**

- resumen: Al exportar el informe mensual a PDF, varias tablas salen cortadas por el margen derecho y algunos datos numéricos quedan incompletos, mientras que en pantalla se ven bien. La clienta necesita resolverlo antes de fin de mes porque el informe se envía a dirección
- producto: exportación del informe a PDF
- accion: corregir el formato de las tablas al exportar el informe a PDF

**Respuesta a puntuar**

- resumen: La usuaria reporta que las tablas del informe mensual en PDF se cortan por el margen derecho y algunos datos numéricos no aparecen completos al exportar, aunque en pantalla se visualizan bien. Solicita que se resuelva antes de fin de mes porque el informe se envía a dirección.
- producto: exportación de informes a PDF
- accion: corregir el formato de las tablas en la exportación a PDF


---

## Elemento 02

**Ticket**

> Asunto: Lector de código de barras no reconocido
> 
> Buenas,
> 
> El lector de códigos de barras Zebra DS2208 que usamos en el almacén ha dejado de funcionar en los tres ordenadores donde lo probamos, conectado por USB. Windows no lo detecta en ninguno, aparece como "dispositivo desconocido" en el administrador de dispositivos.
> 
> Lo hemos probado con otro cable USB y el problema persiste. Necesitamos que funcione cuanto antes porque paramos el proceso de recepción de mercancía.
> 
> Un saludo,
> Javier Coll

**Ground truth**

- resumen: El lector de códigos de barras Zebra DS2208 del almacén ha dejado de funcionar en los tres ordenadores probados: Windows no lo reconoce y lo muestra como dispositivo desconocido. El fallo persiste con otro cable y ha detenido la recepción de mercancía
- producto: lector de códigos Zebra DS2208
- accion: diagnosticar por qué Windows no detecta el lector conectado por USB

**Respuesta a puntuar**

- resumen: El lector de códigos de barras Zebra DS2208 no es reconocido por Windows en tres ordenadores, lo que bloquea el proceso de recepción de mercancía.
- producto: lector de códigos de barras
- accion: instalar los controladores adecuados para el lector Zebra DS2208


---

## Elemento 03

**Ticket**

> Asunto: Fallo al subir archivos grandes
> 
> Buenas,
> 
> Cuando intentamos subir archivos de más de 500MB, la subida falla siempre en el mismo punto, alrededor del 60% del progreso, y hay que empezar de nuevo. Con archivos más pequeños no tenemos ningún problema.
> 
> Esto nos afecta especialmente al subir los vídeos de formación del equipo.
> 
> Gracias,
> Óscar Vidal

**Ground truth**

- resumen: La subida de archivos de más de 500 MB falla siempre alrededor del 60%, obligando a reiniciar. Los archivos pequeños funcionan correctamente y el problema afecta especialmente a los vídeos de formación.
- producto: subida de archivos grandes
- accion: Revisar el límite de tamaño y el tiempo de espera de las subidas, además de los logs del servidor para localizar el fallo alrededor del 60%

**Respuesta a puntuar**

- resumen: Los archivos de más de 500MB fallan siempre al subirse, deteniéndose en torno al 60% del progreso y obligando a reiniciar el proceso, lo que afecta especialmente a la subida de los vídeos de formación del equipo.
- producto: subida de archivos grandes
- accion: investigar el fallo en la subida de archivos superiores a 500MB


---

## Elemento 04

**Ticket**

> Asunto: Muchas gracias por la ayuda de ayer
> 
> Hola,
> 
> Solo quería escribir para agradecer a la persona que me atendió ayer por chat, creo que se llamaba Ana. Tenía un problema con la sincronización de mis archivos que llevaba días dándome dolores de cabeza, y en diez minutos me lo resolvió y además me explicó por qué pasaba para que no volviera a ocurrir.
> 
> Ese tipo de atención marca la diferencia. Seguiré siendo cliente sin duda.
> 
> Un saludo y gracias de nuevo,
> Sonia P.

**Ground truth**

- resumen: El cliente agradece la atención recibida por chat: Ana resolvió en diez minutos un problema de sincronización de archivos y le explicó la causa. Indica que seguirá siendo cliente
- producto: sincronización de archivos
- accion: agradecer a Ana

**Respuesta a puntuar**

- resumen: El usuario agradece la ayuda recibida por un técnico en la resolución de un problema de sincronización de archivos.
- producto: sincronización de archivos
- accion: registrar el agradecimiento del usuario


---

## Elemento 05

**Ticket**

> Asunto: La app se cierra sola constantemente
> 
> Llevo dos días con la aplicación cerrándose sola cada pocos minutos, sobre todo cuando intento subir una foto o un documento. Es realmente frustrante porque pierdo el trabajo que estaba haciendo cada vez que pasa.
> 
> Tengo un iPhone 13 con la última versión de iOS y la app también actualizada a la última versión disponible. He probado a desinstalarla y volver a instalarla y sigue exactamente igual.
> 
> Esto me está afectando bastante porque uso la app a diario para el trabajo. Espero que podáis solucionarlo pronto.
> 
> Gracias,
> Isabel Ruiz

**Ground truth**

- resumen: La aplicación se cierra sola cada pocos minutos desde hace dos días, sobre todo al subir una foto o un documento, con pérdida del trabajo en curso. Ocurre en un iPhone 13 con iOS y app actualizados y persiste tras reinstalar
- producto: app móvil
- accion: diagnosticar el cierre inesperado de la app al subir archivos multimedia

**Respuesta a puntuar**

- resumen: La usuaria reporta que la aplicación lleva dos días cerrándose sola de forma repetida, especialmente al subir fotos o documentos, y que el problema persiste tras reinstalarla y pese a tener el dispositivo y la app actualizados; esto afecta a su uso diario de la app para el trabajo.
- producto: subida de fotos y documentos
- accion: investigar los cierres inesperados de la app al subir archivos en iOS


---

## Elemento 06

**Ticket**

> Asunto: No puedo entrar como administrador
> 
> Hola,
> 
> Desde que cambié mi contraseña ayer no consigo acceder al portal web con mi cuenta de administrador. Me sale un error 403 "Acceso denegado" nada más introducir las credenciales, aunque estoy seguro de que son correctas porque las acabo de resetear.
> 
> Necesito entrar hoy para aprobar unos permisos pendientes del equipo.
> 
> Gracias,
> Marta Iglesias

**Ground truth**

- resumen: La usuaria no puede acceder al portal web con su cuenta de administrador desde que cambió la contraseña ayer: recibe un error 403 nada más introducir credenciales que sabe correctas. Necesita entrar hoy para aprobar permisos pendientes del equipo
- producto: acceso de administrador al portal web
- accion: revisar los permisos de la cuenta de administrador que devuelve un error 403

**Respuesta a puntuar**

- resumen: La usuaria no puede acceder al portal web con su cuenta de administrador tras cambiar la contraseña, recibiendo un error de acceso denegado, y necesita resolverlo hoy para aprobar permisos pendientes de su equipo.
- producto: acceso de cuenta administrador
- accion: restablecer el acceso de la cuenta de administrador


---

## Elemento 07

**Ticket**

> Asunto: Fallo al subir archivos grandes
> 
> Buenas,
> 
> Cuando intentamos subir archivos de más de 500MB, la subida falla siempre en el mismo punto, alrededor del 60% del progreso, y hay que empezar de nuevo. Con archivos más pequeños no tenemos ningún problema.
> 
> Esto nos afecta especialmente al subir los vídeos de formación del equipo.
> 
> Gracias,
> Óscar Vidal

**Ground truth**

- resumen: La subida de archivos de más de 500 MB falla siempre alrededor del 60%, obligando a reiniciar. Los archivos pequeños funcionan correctamente y el problema afecta especialmente a los vídeos de formación.
- producto: subida de archivos grandes
- accion: Revisar el límite de tamaño y el tiempo de espera de las subidas, además de los logs del servidor para localizar el fallo alrededor del 60%

**Respuesta a puntuar**

- resumen: El usuario reporta que la subida de archivos grandes de más de 500MB falla alrededor del 60% del progreso, afectando especialmente al subir vídeos de formación. El problema no ocurre con archivos más pequeños.
- producto: subida de archivos
- accion: investigar el límite de tamaño de archivo en la subida


---

## Elemento 08

**Ticket**

> Asunto: Soporte telefónico del plan Enterprise
> 
> Hola,
> 
> Estamos valorando pasar al plan Enterprise y nos gustaría confirmar si incluye soporte telefónico disponible 24 horas los 7 días de la semana, o si el soporte fuera de horario laboral es solo por email.
> 
> Gracias de antemano,
> Tomás Ferrer

**Ground truth**

- resumen: Quieren confirmar si el plan Enterprise incluye soporte telefónico 24/7 o si fuera del horario laboral el soporte es únicamente por email.
- producto: soporte telefónico Enterprise
- accion: confirmar si el plan Enterprise incluye soporte telefónico 24/7

**Respuesta a puntuar**

- resumen: Un cliente que evalúa contratar el plan Enterprise pregunta si este incluye soporte telefónico disponible las 24 horas del día, los 7 días de la semana, o si fuera del horario laboral la atención se limita a email.
- producto: soporte telefónico plan Enterprise
- accion: confirmar la disponibilidad de soporte telefónico 24/7 en el plan Enterprise


---

## Elemento 09

**Ticket**

> Asunto: Enhorabuena por el nuevo dashboard
> 
> Hola,
> 
> Solo quería escribiros para felicitaros por el rediseño del dashboard que lanzasteis la semana pasada. Es mucho más intuitivo que el anterior y hemos notado que el equipo tarda menos en encontrar lo que necesita.
> 
> Seguid así.
> 
> Un saludo,
> Patricia Núñez

**Ground truth**

- resumen: La clienta felicita al equipo por el rediseño del dashboard lanzado la semana pasada: lo considera más intuitivo que el anterior y ha notado que su equipo tarda menos en encontrar lo que necesita
- producto: rediseño del dashboard
- accion: trasladar la felicitación al equipo responsable del rediseño

**Respuesta a puntuar**

- resumen: El usuario felicita al equipo por el rediseño del dashboard reciente, destacando su mayor facilidad de uso.
- producto: dashboard
- accion: agradecer la retroalimentación a Patricia Núñez


---

## Elemento 10

**Ticket**

> Asunto: Cómo cambiar el idioma de la cuenta
> 
> Hola,
> 
> Es una pregunta rápida: ¿dónde puedo cambiar el idioma de la interfaz? Actualmente está en inglés y me gustaría cambiarlo a español. He mirado en los ajustes generales pero no encuentro la opción.
> 
> Gracias de antemano por la ayuda.
> 
> Saludos,
> Pedro Sánchez

**Ground truth**

- resumen: El usuario pregunta dónde cambiar el idioma de la interfaz, que está en inglés, a español; no encuentra la opción en los ajustes generales
- producto: idioma de la interfaz
- accion: indicar dónde se cambia el idioma de la app

**Respuesta a puntuar**

- resumen: El usuario pregunta cómo cambiar el idioma de la interfaz a español, ya que actualmente está en inglés.
- producto: configuración de idioma
- accion: indicar al usuario dónde encontrar la opción para cambiar el idioma


---

## Elemento 11

**Ticket**

> Asunto: Error al exportar informes en PDF
> 
> Hola,
> 
> Cuando intento exportar cualquier informe a PDF desde el panel de analíticas, el archivo se descarga pero aparece en blanco, sin contenido. Antes funcionaba sin problema, empezó a fallar hace un par de días, creo que después de la última actualización.
> 
> Lo he probado con varios informes distintos y pasa siempre lo mismo. La exportación a Excel sí funciona bien, el problema es solo con el PDF.
> 
> Necesitaría que se solucionara pronto porque tengo que enviar estos informes a mi equipo cada semana.
> 
> Saludos,
> Carlos Vega

**Ground truth**

- resumen: La exportación de informes a PDF desde el panel de analíticas genera archivos en blanco desde hace un par de días, al parecer tras la última actualización; la exportación a Excel funciona. El usuario necesita resolverlo pronto porque envía estos informes a su equipo cada semana
- producto: exportación PDF
- accion: revisar la generación de PDF en el panel de analíticas

**Respuesta a puntuar**

- resumen: El usuario reporta que los informes exportados a PDF desde el panel de analíticas aparecen en blanco, sin contenido, desde hace dos días. El problema afecta la capacidad de enviar informes a su equipo semanalmente.
- producto: exportación PDF
- accion: investigar el problema de exportación a PDF en el panel de analíticas


---

## Elemento 12

**Ticket**

> Asunto: La tablet de firmas se apaga sola
> 
> Buenas,
> 
> La tablet Samsung Galaxy Tab que usamos para que los clientes firmen la recepción de entregas se apaga sola varias veces al día, incluso con la batería por encima del 80%. Ya la hemos reiniciado y actualizado el sistema y sigue igual.
> 
> Esto nos está retrasando bastante las rutas de reparto porque tenemos que reiniciarla en plena calle.
> 
> Saludos,
> Manuel Torres

**Ground truth**

- resumen: La tablet Samsung Galaxy Tab usada para la firma de entregas se apaga sola varias veces al día incluso con más del 80 % de batería, y el fallo persiste tras reiniciarla y actualizar el sistema. Está retrasando las rutas de reparto
- producto: tablet Samsung Galaxy Tab
- accion: diagnosticar los apagados espontáneos de la tablet de firmas

**Respuesta a puntuar**

- resumen: El usuario informa de que la tablet Samsung Galaxy Tab utilizada para la firma de recepción de entregas se apaga sola varias veces al día pese a tener buena carga y haber sido reiniciada y actualizada, lo que está retrasando las rutas de reparto.
- producto: tablet de firmas
- accion: gestionar la revisión técnica o sustitución de la tablet


---

## Elemento 13

**Ticket**

> Asunto: Exportar historial de tickets a CSV
> 
> Hola,
> 
> Nos gustaría saber si existe alguna forma de exportar el historial completo de tickets de soporte a un fichero CSV. Queremos hacer nuestro propio análisis interno de tiempos de respuesta.
> 
> No es urgente, es más una duda de cara a un informe trimestral que estamos preparando.
> 
> Un saludo,
> Fernando Lara

**Ground truth**

- resumen: El cliente pregunta si es posible exportar el historial completo de tickets de soporte a un fichero CSV para analizar por su cuenta los tiempos de respuesta. Indica que no es urgente
- producto: exportación del historial de tickets
- accion: informar sobre la exportación del historial de tickets a CSV

**Respuesta a puntuar**

- resumen: El usuario pregunta por la posibilidad de exportar el historial de tickets a CSV para análisis interno, sin urgencia.
- producto: exportación de datos
- accion: informar sobre opciones de exportación de historial de tickets


---

## Elemento 14

**Ticket**

> Asunto: Límite de peticiones de la API
> 
> Hola,
> 
> Estamos integrando vuestra API en nuestro sistema interno y no encontramos en la documentación si existe un límite de peticiones por minuto o por día. ¿Podríais indicarnos cuál es el límite del plan que tenemos contratado?
> 
> Gracias de antemano,
> Sergio Beltrán

**Ground truth**

- resumen: El cliente integra la API y necesita saber cuál es el límite de peticiones por minuto o por día.
- producto: límites de la API
- accion: informar del límite de peticiones del plan contratado

**Respuesta a puntuar**

- resumen: El usuario solicita información sobre el límite de peticiones por minuto o por día en la API para el plan contratado.
- producto: API
- accion: revisar los límites de peticiones para el plan contratado


---

## Elemento 15

**Ticket**

> Asunto: Exportar historial de tickets a CSV
> 
> Hola,
> 
> Nos gustaría saber si existe alguna forma de exportar el historial completo de tickets de soporte a un fichero CSV. Queremos hacer nuestro propio análisis interno de tiempos de respuesta.
> 
> No es urgente, es más una duda de cara a un informe trimestral que estamos preparando.
> 
> Un saludo,
> Fernando Lara

**Ground truth**

- resumen: El cliente pregunta si es posible exportar el historial completo de tickets de soporte a un fichero CSV para analizar por su cuenta los tiempos de respuesta. Indica que no es urgente
- producto: exportación del historial de tickets
- accion: informar sobre la exportación del historial de tickets a CSV

**Respuesta a puntuar**

- resumen: El usuario pregunta si es posible exportar el historial completo de tickets de soporte a un fichero CSV para realizar un análisis interno de tiempos de respuesta de cara a un informe trimestral; indica que no es urgente.
- producto: exportación de historial de tickets
- accion: informar al usuario sobre la disponibilidad de exportación del historial de tickets a CSV


---

## Elemento 16

**Ticket**

> Asunto: El inicio de sesión con Google no funciona
> 
> Buenas,
> 
> Desde ayer por la tarde el inicio de sesión con SSO de Google deja de funcionar: tras introducir las credenciales de Google, la página redirige a una pantalla completamente en blanco y se queda así.
> 
> Todo el departamento comercial usa este acceso, así que ahora mismo nadie del equipo puede entrar a la plataforma.
> 
> Saludos,
> Álvaro Nieto

**Ground truth**

- resumen: El acceso mediante SSO de Google dejó de funcionar ayer por la tarde: tras introducir las credenciales, la página queda en blanco. Todo el departamento comercial está afectado y actualmente nadie puede acceder a la plataforma.
- producto: inicio de sesión SSO Google
- accion: revisar la redirección del SSO de Google que muestra una pantalla en blanco

**Respuesta a puntuar**

- resumen: Desde ayer por la tarde, el inicio de sesión con SSO de Google no funciona y redirige a una pantalla en blanco, afectando al departamento comercial.
- producto: SSO de Google
- accion: investigar el problema de inicio de sesión con SSO de Google


---

## Elemento 17

**Ticket**

> Asunto: Sugerencia - modo oscuro en la app móvil
> 
> Hola equipo,
> 
> Solo quería comentar que sería genial si añadierais un modo oscuro a la aplicación móvil. Uso la app por la noche bastante a menudo y la pantalla en blanco cansa mucho la vista.
> 
> No es nada urgente, simplemente una idea que se me ocurrió y quería compartir. Por lo demás, la app funciona genial, la uso todos los días sin ningún problema.
> 
> Gracias por el trabajo que hacéis.
> 
> Javier R.

**Ground truth**

- resumen: El usuario sugiere añadir un modo oscuro a la aplicación móvil porque la pantalla blanca cansa la vista al usarla de noche. Aclara que no es urgente y que la app funciona bien
- producto: app móvil
- accion: estudiar la sugerencia del modo oscuro de la app

**Respuesta a puntuar**

- resumen: El usuario sugiere añadir un modo oscuro en la aplicación móvil para reducir el cansancio visual por la noche.
- producto: aplicación móvil
- accion: considerar la implementación de un modo oscuro en la aplicación móvil


---

## Elemento 18

**Ticket**

> Asunto: No puedo entrar como administrador
> 
> Hola,
> 
> Desde que cambié mi contraseña ayer no consigo acceder al portal web con mi cuenta de administrador. Me sale un error 403 "Acceso denegado" nada más introducir las credenciales, aunque estoy seguro de que son correctas porque las acabo de resetear.
> 
> Necesito entrar hoy para aprobar unos permisos pendientes del equipo.
> 
> Gracias,
> Marta Iglesias

**Ground truth**

- resumen: La usuaria no puede acceder al portal web con su cuenta de administrador desde que cambió la contraseña ayer: recibe un error 403 nada más introducir credenciales que sabe correctas. Necesita entrar hoy para aprobar permisos pendientes del equipo
- producto: acceso de administrador al portal web
- accion: revisar los permisos de la cuenta de administrador que devuelve un error 403

**Respuesta a puntuar**

- resumen: El usuario no puede acceder como administrador debido a un error 403 'Acceso denegado' y necesita resolverlo hoy para aprobar permisos pendientes.
- producto: inicio de sesión
- accion: revisar los permisos del usuario en el sistema


---

## Elemento 19

**Ticket**

> Asunto: La impresora de etiquetas imprime con rayas
> 
> Hola,
> 
> La impresora de etiquetas Zebra ZD420 ha empezado a imprimir con rayas horizontales en todas las etiquetas desde que actualizamos el driver la semana pasada. Hemos probado con etiquetas nuevas y limpiando el cabezal, y el problema sigue igual.
> 
> Necesitamos que quede resuelto pronto porque afecta a todo el etiquetado de salida de almacén.
> 
> Gracias,
> Rubén Antón

**Ground truth**

- resumen: Impresora Zebra ZD420 imprime con rayas horizontales desde la actualización del driver. Se han probado etiquetas nuevas y limpieza del cabezal sin solución. El problema afecta al etiquetado de salida de almacén y requiere una solución urgente.
- producto: impresora de etiquetas Zebra
- accion: reinstalar o volver temporalmente al driver anterior para confirmar si la actualización es la causa

**Respuesta a puntuar**

- resumen: El usuario informa de que la impresora de etiquetas Zebra ZD420 imprime con rayas horizontales en todas las etiquetas desde que se actualizó el driver, un problema que persiste tras probar con etiquetas nuevas y limpiar el cabezal, y que afecta a todo el etiquetado de salida de almacén.
- producto: impresora de etiquetas Zebra ZD420
- accion: revisar el cabezal de impresión y el driver de la impresora Zebra ZD420


---

## Elemento 20

**Ticket**

> Asunto: URGENTE - Caída total del servicio en producción
> 
> Esto es inaceptable. Llevamos más de 40 minutos con el servicio completamente caído en producción. Todos nuestros clientes están viendo un error 500 en la web y no podemos procesar ningún pedido.
> 
> Ya es la TERCERA vez este mes que pasa esto. Necesito una solución YA o vamos a tener que plantearnos seriamente cambiar de proveedor. Estamos perdiendo dinero cada minuto que esto sigue así.
> 
> Adjunto capturas de pantalla del error. Contactad conmigo por teléfono en cuanto veáis esto, es prioritario.
> 
> Roberto Fernández
> Director de Operaciones

**Ground truth**

- resumen: El servicio en producción lleva más de 40 minutos caído y los clientes ven un error 500, por lo que no se pueden procesar pedidos. Es la tercera caída del mes y se plantea cambiar de proveedor
- producto: servicio en producción
- accion: restablecer el servicio caído en producción

**Respuesta a puntuar**

- resumen: El cliente reporta una caída total del servicio en producción desde hace más de 40 minutos, con error 500 visible para todos sus clientes e imposibilidad de procesar pedidos; indica que es la tercera vez que ocurre este mes y advierte que perderá dinero mientras persista la incidencia.
- producto: servicio web de producción
- accion: escalar la incidencia como caída crítica al equipo de infraestructura y contactar telefónicamente al cliente de inmediato


---

## Elemento 21

**Ticket**

> Asunto: Cobro duplicado en la factura de este mes
> 
> Hola,
> 
> Al revisar el extracto de la tarjeta he visto que nos habéis cobrado dos veces la cuota mensual: una vez con la factura #4521 y otra con la #4522, ambas por el mismo importe y en la misma fecha.
> 
> Necesito que me confirméis si es un error del sistema y que se nos devuelva el cargo duplicado lo antes posible.
> 
> Gracias de antemano,
> Cristina Moles

**Ground truth**

- resumen: La clienta detecta en el extracto de la tarjeta dos cobros de la cuota mensual, en las facturas #4521 y #4522, por el mismo importe y fecha. Pide confirmar si es un error del sistema y que se devuelva el cargo duplicado lo antes posible
- producto: cobro de la cuota mensual
- accion: verificar el cobro duplicado de las facturas #4521 y #4522 y reembolsarlo

**Respuesta a puntuar**

- resumen: El usuario reporta un cobro duplicado en su factura del mes y solicita su devolución inmediata.
- producto: facturas
- accion: revisar las facturas duplicadas y proceder a la devolución del cargo


---

## Elemento 22

**Ticket**

> Asunto: Muchas gracias por la ayuda de ayer
> 
> Hola,
> 
> Solo quería escribir para agradecer a la persona que me atendió ayer por chat, creo que se llamaba Ana. Tenía un problema con la sincronización de mis archivos que llevaba días dándome dolores de cabeza, y en diez minutos me lo resolvió y además me explicó por qué pasaba para que no volviera a ocurrir.
> 
> Ese tipo de atención marca la diferencia. Seguiré siendo cliente sin duda.
> 
> Un saludo y gracias de nuevo,
> Sonia P.

**Ground truth**

- resumen: El cliente agradece la atención recibida por chat: Ana resolvió en diez minutos un problema de sincronización de archivos y le explicó la causa. Indica que seguirá siendo cliente
- producto: sincronización de archivos
- accion: agradecer a Ana

**Respuesta a puntuar**

- resumen: La clienta agradece la rápida resolución de un problema de sincronización de archivos que arrastraba desde hacía días, atendido por chat en diez minutos, y confirma que continuará siendo cliente.
- producto: sincronización de archivos
- accion: trasladar el agradecimiento al agente que atendió el caso y registrar la incidencia como resuelta satisfactoriamente


---

## Elemento 23

**Ticket**

> Asunto: Soporte telefónico del plan Enterprise
> 
> Hola,
> 
> Estamos valorando pasar al plan Enterprise y nos gustaría confirmar si incluye soporte telefónico disponible 24 horas los 7 días de la semana, o si el soporte fuera de horario laboral es solo por email.
> 
> Gracias de antemano,
> Tomás Ferrer

**Ground truth**

- resumen: Quieren confirmar si el plan Enterprise incluye soporte telefónico 24/7 o si fuera del horario laboral el soporte es únicamente por email.
- producto: soporte telefónico Enterprise
- accion: confirmar si el plan Enterprise incluye soporte telefónico 24/7

**Respuesta a puntuar**

- resumen: El usuario consulta si el plan Enterprise incluye soporte telefónico las 24 horas del día, los 7 días de la semana.
- producto: plan Enterprise
- accion: revisar las características del plan Enterprise


---

## Elemento 24

**Ticket**

> Asunto: Lector de código de barras no reconocido
> 
> Buenas,
> 
> El lector de códigos de barras Zebra DS2208 que usamos en el almacén ha dejado de funcionar en los tres ordenadores donde lo probamos, conectado por USB. Windows no lo detecta en ninguno, aparece como "dispositivo desconocido" en el administrador de dispositivos.
> 
> Lo hemos probado con otro cable USB y el problema persiste. Necesitamos que funcione cuanto antes porque paramos el proceso de recepción de mercancía.
> 
> Un saludo,
> Javier Coll

**Ground truth**

- resumen: El lector de códigos de barras Zebra DS2208 del almacén ha dejado de funcionar en los tres ordenadores probados: Windows no lo reconoce y lo muestra como dispositivo desconocido. El fallo persiste con otro cable y ha detenido la recepción de mercancía
- producto: lector de códigos Zebra DS2208
- accion: diagnosticar por qué Windows no detecta el lector conectado por USB

**Respuesta a puntuar**

- resumen: El usuario informa de que el lector de código de barras Zebra DS2208 no es reconocido por Windows en tres equipos del almacén, apareciendo como dispositivo desconocido incluso tras probar con otro cable USB. La avería detiene el proceso de recepción de mercancía, por lo que solicita una solución urgente.
- producto: lector de código de barras
- accion: diagnosticar el fallo de detección USB del lector Zebra DS2208


---

## Elemento 25

**Ticket**

> Asunto: El chat en directo no carga en Safari
> 
> Hola,
> 
> El widget de chat en directo de vuestra web no llega a cargar cuando lo abrimos desde Safari en Mac, se queda con el círculo girando indefinidamente. En Chrome, en el mismo ordenador, funciona sin ningún problema.
> 
> Lo hemos probado en dos Mac distintos con el mismo resultado.
> 
> Un saludo,
> Diego Prados

**Ground truth**

- resumen: El chat en directo de la web se queda cargando indefinidamente en Safari sobre Mac, en dos equipos distintos, mientras que en Chrome funciona sin problema
- producto: chat en directo
- accion: provocar el fallo de carga del chat en directo en Safari para Mac

**Respuesta a puntuar**

- resumen: El widget de chat en directo no se carga en Safari en Mac, permaneciendo en bucle, mientras que en Chrome funciona correctamente. Impacto en la interacción con el servicio de soporte.
- producto: widget de chat en directo
- accion: investigar el comportamiento del widget de chat en directo en Safari


---

## Elemento 26

**Ticket**

> Asunto: TaskFlow se congela con proyectos grandes
> 
> Hola equipo,
> 
> La aplicación de escritorio TaskFlow se queda completamente congelada cada vez que intento abrir uno de nuestros proyectos con más de 200 tareas. Tengo que forzar el cierre desde el administrador de tareas.
> 
> Con proyectos pequeños funciona perfectamente, el problema aparece solo a partir de cierto volumen. Llevo así desde la actualización de la semana pasada.
> 
> Saludos,
> Elena Ruiz

**Ground truth**

- resumen: La aplicación de escritorio TaskFlow se congela al abrir proyectos de más de 200 tareas y obliga a forzar el cierre, mientras que con proyectos pequeños funciona. El fallo aparece desde la actualización de la semana pasada
- producto: apertura de proyectos en TaskFlow
- accion: diagnosticar el bloqueo al abrir proyectos de gran volumen tras la última actualización

**Respuesta a puntuar**

- resumen: La usuaria informa de que la aplicación de escritorio TaskFlow se congela por completo al intentar abrir proyectos con más de 200 tareas, obligándola a forzar el cierre, y que el fallo comenzó tras la actualización de la semana anterior.
- producto: apertura de proyectos grandes
- accion: investigar el congelamiento de la aplicación al cargar proyectos con más de 200 tareas tras la última actualización


---

## Elemento 27

**Ticket**

> Asunto: No puedo acceder a mi cuenta desde ayer
> 
> Buenas,
> 
> Desde ayer por la tarde no consigo iniciar sesión en la plataforma. Cuando introduzco mi usuario y contraseña me sale un mensaje de "error de autenticación" aunque estoy seguro de que los datos son correctos, porque los tengo guardados en el gestor de contraseñas.
> 
> He probado a reiniciar el router y a usar otro navegador (Chrome y Firefox) y el problema persiste. Necesito entrar hoy mismo porque tengo que enviar un informe a un cliente y todo está en la plataforma.
> 
> Un saludo,
> Marta G.

**Ground truth**

- resumen: El usuario no puede iniciar sesión en la plataforma desde ayer: recibe un error de autenticación con credenciales correctas, aun tras reiniciar el router y cambiar de navegador. Necesita acceder hoy para enviar un informe a un cliente
- producto: inicio de sesión
- accion: investigar por qué la autenticación de la cuenta falla con credenciales correctas

**Respuesta a puntuar**

- resumen: La usuaria no puede iniciar sesión en la plataforma desde la tarde anterior, recibiendo un error de autenticación pese a usar credenciales correctas, y necesita acceder ese mismo día para enviar un informe a un cliente.
- producto: inicio de sesión
- accion: revisar el fallo de autenticación en la cuenta de la usuaria


---

## Elemento 28

**Ticket**

> Asunto: Límite de peticiones de la API
> 
> Hola,
> 
> Estamos integrando vuestra API en nuestro sistema interno y no encontramos en la documentación si existe un límite de peticiones por minuto o por día. ¿Podríais indicarnos cuál es el límite del plan que tenemos contratado?
> 
> Gracias de antemano,
> Sergio Beltrán

**Ground truth**

- resumen: El cliente integra la API y necesita saber cuál es el límite de peticiones por minuto o por día.
- producto: límites de la API
- accion: informar del límite de peticiones del plan contratado

**Respuesta a puntuar**

- resumen: El cliente está integrando la API en su sistema interno y no ha encontrado en la documentación si existe un límite de peticiones por minuto o por día, por lo que solicita que se le indique el límite correspondiente a su plan contratado.
- producto: límites de la API
- accion: informar al cliente sobre el límite de peticiones de su plan contratado


---

## Elemento 29

**Ticket**

> Asunto: TaskFlow se congela con proyectos grandes
> 
> Hola equipo,
> 
> La aplicación de escritorio TaskFlow se queda completamente congelada cada vez que intento abrir uno de nuestros proyectos con más de 200 tareas. Tengo que forzar el cierre desde el administrador de tareas.
> 
> Con proyectos pequeños funciona perfectamente, el problema aparece solo a partir de cierto volumen. Llevo así desde la actualización de la semana pasada.
> 
> Saludos,
> Elena Ruiz

**Ground truth**

- resumen: La aplicación de escritorio TaskFlow se congela al abrir proyectos de más de 200 tareas y obliga a forzar el cierre, mientras que con proyectos pequeños funciona. El fallo aparece desde la actualización de la semana pasada
- producto: apertura de proyectos en TaskFlow
- accion: diagnosticar el bloqueo al abrir proyectos de gran volumen tras la última actualización

**Respuesta a puntuar**

- resumen: La aplicación TaskFlow se congela al abrir proyectos con más de 200 tareas desde la actualización de la semana pasada.
- producto: TaskFlow
- accion: investigar el comportamiento de TaskFlow con proyectos grandes


---

## Elemento 30

**Ticket**

> Asunto: El buscador interno no encuentra resultados
> 
> Hola,
> 
> El buscador interno de documentos no devuelve resultados aunque el término que busco aparece claramente en varios documentos que sé que existen. Lo he probado con distintas palabras clave y pasa siempre lo mismo.
> 
> Antes de la última actualización funcionaba con normalidad.
> 
> Un saludo,
> Beatriz Solano

**Ground truth**

- resumen: El buscador interno de documentos no devuelve resultados, aunque los términos buscados aparecen en documentos existentes. El problema comenzó tras la última actualización.
- producto: buscador interno de documentos
- accion: revisar la última actualización y comprobar el servicio de indexación/búsqueda

**Respuesta a puntuar**

- resumen: La usuaria informa de que el buscador interno de documentos deja de devolver resultados con cualquier término de búsqueda, pese a que los documentos existen, y señala que el fallo comenzó tras la última actualización.
- producto: buscador interno de documentos
- accion: investigar el fallo del buscador introducido tras la última actualización


---

## Elemento 31

**Ticket**

> Asunto: Cómo cambiar el idioma de la cuenta
> 
> Hola,
> 
> Es una pregunta rápida: ¿dónde puedo cambiar el idioma de la interfaz? Actualmente está en inglés y me gustaría cambiarlo a español. He mirado en los ajustes generales pero no encuentro la opción.
> 
> Gracias de antemano por la ayuda.
> 
> Saludos,
> Pedro Sánchez

**Ground truth**

- resumen: El usuario pregunta dónde cambiar el idioma de la interfaz, que está en inglés, a español; no encuentra la opción en los ajustes generales
- producto: idioma de la interfaz
- accion: indicar dónde se cambia el idioma de la app

**Respuesta a puntuar**

- resumen: El usuario pregunta dónde puede cambiar el idioma de la interfaz de inglés a español, ya que no ha encontrado la opción en los ajustes generales.
- producto: idioma de la interfaz
- accion: indicar al usuario la ruta para cambiar el idioma de la interfaz a español


---

## Elemento 32

**Ticket**

> Asunto: Cobro duplicado en la factura de este mes
> 
> Hola,
> 
> Al revisar el extracto de la tarjeta he visto que nos habéis cobrado dos veces la cuota mensual: una vez con la factura #4521 y otra con la #4522, ambas por el mismo importe y en la misma fecha.
> 
> Necesito que me confirméis si es un error del sistema y que se nos devuelva el cargo duplicado lo antes posible.
> 
> Gracias de antemano,
> Cristina Moles

**Ground truth**

- resumen: La clienta detecta en el extracto de la tarjeta dos cobros de la cuota mensual, en las facturas #4521 y #4522, por el mismo importe y fecha. Pide confirmar si es un error del sistema y que se devuelva el cargo duplicado lo antes posible
- producto: cobro de la cuota mensual
- accion: verificar el cobro duplicado de las facturas #4521 y #4522 y reembolsarlo

**Respuesta a puntuar**

- resumen: La clienta informa de un cobro duplicado de la cuota mensual, reflejado en dos facturas distintas por el mismo importe y fecha, y solicita confirmación del error y la devolución del cargo repetido con la mayor brevedad posible.
- producto: cobro de cuota mensual
- accion: verificar el cobro duplicado entre las facturas #4521 y #4522 y tramitar la devolución del importe repetido


---

## Elemento 33

**Ticket**

> Asunto: Tablas cortadas en el informe PDF
> 
> Hola,
> 
> Cuando genero el informe mensual en PDF desde la plataforma, varias de las tablas aparecen cortadas por el margen derecho y algunos datos numéricos no se muestran completos. En pantalla se ven bien, el problema es solo al exportar.
> 
> Necesitaría que se solucionara antes de fin de mes porque este informe se lo enviamos a dirección.
> 
> Gracias,
> Laura Gimeno

**Ground truth**

- resumen: Al exportar el informe mensual a PDF, varias tablas salen cortadas por el margen derecho y algunos datos numéricos quedan incompletos, mientras que en pantalla se ven bien. La clienta necesita resolverlo antes de fin de mes porque el informe se envía a dirección
- producto: exportación del informe a PDF
- accion: corregir el formato de las tablas al exportar el informe a PDF

**Respuesta a puntuar**

- resumen: El usuario reporta que las tablas en el informe PDF generado desde la plataforma aparecen cortadas, afectando la visualización de datos numéricos. La solución se requiere antes de fin de mes debido al envío a la dirección.
- producto: exportación PDF
- accion: investigar el problema de visualización en la exportación PDF


---

## Elemento 34

**Ticket**

> Asunto: Cortes de conexión constantes con la VPN nueva
> 
> Buenas tardes,
> 
> Desde que migrasteis a la nueva VPN corporativa el lunes, perdemos la conexión con el servidor cada 10 o 15 minutos. Se reconecta sola al cabo de un rato, pero mientras tanto no podemos trabajar con los ficheros compartidos.
> 
> Le pasa a todo el equipo de contabilidad, no es solo mi ordenador. Antes de la migración no teníamos este problema.
> 
> Gracias,
> Roberto Sáez

**Ground truth**

- resumen: Tras la migración a la nueva VPN corporativa, la conexión con el servidor se corta cada 10 o 15 minutos y se restablece sola, impidiendo trabajar con los ficheros compartidos. Afecta a todo el equipo de contabilidad y no ocurría antes de la migración
- producto: VPN corporativa
- accion: estabilizar la conexión de la nueva VPN corporativa con el servidor

**Respuesta a puntuar**

- resumen: El usuario reporta cortes de conexión recurrentes con la nueva VPN corporativa, que impiden trabajar con los ficheros compartidos y afectan a todo el equipo de contabilidad desde la migración realizada el lunes.
- producto: VPN corporativa nueva
- accion: investigar la estabilidad de la nueva VPN corporativa


---

## Elemento 35

**Ticket**

> Asunto: El inicio de sesión con Google no funciona
> 
> Buenas,
> 
> Desde ayer por la tarde el inicio de sesión con SSO de Google deja de funcionar: tras introducir las credenciales de Google, la página redirige a una pantalla completamente en blanco y se queda así.
> 
> Todo el departamento comercial usa este acceso, así que ahora mismo nadie del equipo puede entrar a la plataforma.
> 
> Saludos,
> Álvaro Nieto

**Ground truth**

- resumen: El acceso mediante SSO de Google dejó de funcionar ayer por la tarde: tras introducir las credenciales, la página queda en blanco. Todo el departamento comercial está afectado y actualmente nadie puede acceder a la plataforma.
- producto: inicio de sesión SSO Google
- accion: revisar la redirección del SSO de Google que muestra una pantalla en blanco

**Respuesta a puntuar**

- resumen: El inicio de sesión mediante SSO de Google ha dejado de funcionar desde la tarde anterior, mostrando una pantalla en blanco tras introducir las credenciales, lo que impide el acceso a la plataforma a todo el departamento comercial.
- producto: inicio de sesión SSO Google
- accion: investigar el fallo de redirección en el inicio de sesión SSO de Google


---

## Elemento 36

**Ticket**

> Asunto: No me llegan las notificaciones por correo
> 
> Buenas tardes,
> 
> Desde hace aproximadamente una semana he dejado de recibir las notificaciones por correo electrónico cuando alguien comenta en mis proyectos. He revisado la carpeta de spam y no está ahí. También he comprobado la configuración de notificaciones en mi perfil y todo parece estar activado correctamente.
> 
> Esto me está haciendo perder actualizaciones importantes del equipo. ¿Podríais revisar si hay algún problema en vuestro sistema de envío de correos, o si es algo de mi cuenta en particular?
> 
> Gracias,
> David Ortiz

**Ground truth**

- resumen: El usuario dejó de recibir hace aproximadamente una semana las notificaciones por correo cuando comentan en sus proyectos; no están en spam y la configuración parece correcta. Pide revisar si el fallo está en el sistema de envío o en su cuenta, porque pierde actualizaciones importantes del equipo
- producto: notificaciones correo electrónico
- accion: revisar el sistema de envío de correos y la cuenta del usuario

**Respuesta a puntuar**

- resumen: El usuario informa de que desde hace aproximadamente una semana no le llegan las notificaciones por correo electrónico cuando alguien comenta en sus proyectos, pese a haber revisado la carpeta de spam y la configuración de su perfil, lo que le hace perder actualizaciones importantes del equipo.
- producto: notificaciones por correo electrónico
- accion: revisar el sistema de envío de notificaciones por correo y verificar si el problema afecta a la cuenta del usuario o al servicio en general


---

## Elemento 37

**Ticket**

> Asunto: Cuenta bloqueada, el enlace de desbloqueo no funciona
> 
> Hola,
> 
> Mi cuenta se bloqueó después de 3 intentos fallidos de inicio de sesión. Me llegó un correo con un enlace para desbloquearla, pero al hacer clic me lleva a una página de error 404.
> 
> Ya he probado desde el móvil y desde otro navegador y el resultado es el mismo. Necesito acceso urgente porque tengo una entrega hoy.
> 
> Gracias,
> Ana Belén Cortés

**Ground truth**

- resumen: La cuenta de la usuaria se bloqueó tras tres intentos fallidos de inicio de sesión y el enlace de desbloqueo recibido por correo lleva a una página de error 404, también desde el móvil y otro navegador. Necesita acceso hoy por una entrega
- producto: enlace de desbloqueo de cuenta
- accion: corregir el enlace de desbloqueo que devuelve un error 404 y restablecer el acceso

**Respuesta a puntuar**

- resumen: El enlace de desbloqueo de la cuenta no funciona, lleva a una página de error 404. El usuario necesita acceso urgente para una entrega hoy.
- producto: enlace de desbloqueo de cuenta
- accion: revisar el enlace de desbloqueo de cuenta para el usuario


---

## Elemento 38

**Ticket**

> Asunto: Duda sobre el IVA de la última factura
> 
> Buenas,
> 
> Revisando la última factura he visto que el IVA aplicado es distinto al de las facturas de meses anteriores, aunque el servicio contratado no ha cambiado. ¿Podríais explicarme a qué se debe la diferencia?
> 
> No es urgente, solo quiero entenderlo antes de pasarlo a contabilidad.
> 
> Gracias,
> Isabel Roldán

**Ground truth**

- resumen: El cliente ha observado que el IVA de la última factura es distinto al de meses anteriores sin que el servicio contratado haya cambiado y pide una explicación. No es urgente
- producto: IVA de la factura
- accion: explicar el motivo del cambio de IVA en la última factura

**Respuesta a puntuar**

- resumen: La clienta señala que el IVA de su última factura difiere del aplicado en meses anteriores pese a no haber cambiado el servicio contratado, y solicita una explicación antes de trasladarlo a contabilidad.
- producto: IVA de la factura
- accion: explicar el motivo del cambio en el porcentaje de IVA aplicado


---

## Elemento 39

**Ticket**

> Asunto: Enhorabuena por el nuevo dashboard
> 
> Hola,
> 
> Solo quería escribiros para felicitaros por el rediseño del dashboard que lanzasteis la semana pasada. Es mucho más intuitivo que el anterior y hemos notado que el equipo tarda menos en encontrar lo que necesita.
> 
> Seguid así.
> 
> Un saludo,
> Patricia Núñez

**Ground truth**

- resumen: La clienta felicita al equipo por el rediseño del dashboard lanzado la semana pasada: lo considera más intuitivo que el anterior y ha notado que su equipo tarda menos en encontrar lo que necesita
- producto: rediseño del dashboard
- accion: trasladar la felicitación al equipo responsable del rediseño

**Respuesta a puntuar**

- resumen: La usuaria felicita al equipo por el rediseño del dashboard lanzado la semana anterior, señalando que resulta más intuitivo y que el equipo reduce el tiempo para encontrar la información que necesita.
- producto: nuevo dashboard
- accion: trasladar el reconocimiento al equipo de diseño y producto


---

## Elemento 40

**Ticket**

> Asunto: El buscador interno no encuentra resultados
> 
> Hola,
> 
> El buscador interno de documentos no devuelve resultados aunque el término que busco aparece claramente en varios documentos que sé que existen. Lo he probado con distintas palabras clave y pasa siempre lo mismo.
> 
> Antes de la última actualización funcionaba con normalidad.
> 
> Un saludo,
> Beatriz Solano

**Ground truth**

- resumen: El buscador interno de documentos no devuelve resultados, aunque los términos buscados aparecen en documentos existentes. El problema comenzó tras la última actualización.
- producto: buscador interno de documentos
- accion: revisar la última actualización y comprobar el servicio de indexación/búsqueda

**Respuesta a puntuar**

- resumen: El buscador interno de documentos no encuentra resultados aunque los términos buscan aparecen en documentos existentes. Antes de la última actualización funcionaba correctamente.
- producto: buscador interno
- accion: investigar el comportamiento del buscador interno tras la última actualización


---

## Elemento 41

**Ticket**

> Asunto: No me llegan las notificaciones por correo
> 
> Buenas tardes,
> 
> Desde hace aproximadamente una semana he dejado de recibir las notificaciones por correo electrónico cuando alguien comenta en mis proyectos. He revisado la carpeta de spam y no está ahí. También he comprobado la configuración de notificaciones en mi perfil y todo parece estar activado correctamente.
> 
> Esto me está haciendo perder actualizaciones importantes del equipo. ¿Podríais revisar si hay algún problema en vuestro sistema de envío de correos, o si es algo de mi cuenta en particular?
> 
> Gracias,
> David Ortiz

**Ground truth**

- resumen: El usuario dejó de recibir hace aproximadamente una semana las notificaciones por correo cuando comentan en sus proyectos; no están en spam y la configuración parece correcta. Pide revisar si el fallo está en el sistema de envío o en su cuenta, porque pierde actualizaciones importantes del equipo
- producto: notificaciones correo electrónico
- accion: revisar el sistema de envío de correos y la cuenta del usuario

**Respuesta a puntuar**

- resumen: El usuario no recibe notificaciones por correo electrónico desde hace una semana, lo que le impide estar al día de las actualizaciones del equipo. Se solicita revisar el sistema de envío de correos o la configuración de la cuenta del usuario.
- producto: notificaciones por correo
- accion: revisar el sistema de envío de correos y la configuración de notificaciones del usuario


---

## Elemento 42

**Ticket**

> Asunto: Dos años sin incidencias, enhorabuena
> 
> Hola,
> 
> Llevamos ya dos años usando la plataforma a diario y en todo este tiempo no hemos tenido ningún problema serio. Solo quería dejarlo constancia porque creo que estas cosas también hay que decirlas, no solo las quejas.
> 
> Gracias por el trabajo.
> 
> Un saludo,
> Carmen Delgado

**Ground truth**

- resumen: El cliente valora que lleva dos años usando la plataforma a diario sin problemas importantes. Y quiere dejar constancia de ello; también es justo reconocer lo que funciona bien, no solo señalar las quejas.
- producto: uso de la plataforma
- accion: agradecer el comentario y trasladarlo al equipo

**Respuesta a puntuar**

- resumen: La clienta informa de que lleva dos años utilizando la plataforma a diario sin haber sufrido incidencias graves y quiere dejar constancia de una experiencia positiva.
- producto: plataforma en general
- accion: registrar el comentario positivo y trasladarlo al equipo correspondiente


---

## Elemento 43

**Ticket**

> Asunto: Cambio a facturación anual pendiente
> 
> Hola,
> 
> Hace dos semanas solicitamos por correo el cambio de nuestra facturación de mensual a anual para aprovechar el descuento, y seguimos recibiendo el cargo mensual de siempre. ¿Podríais confirmarme el estado de esa solicitud?
> 
> Gracias,
> Nuria Campos

**Ground truth**

- resumen: Solicitaron hace dos semanas cambiar la facturación de mensual a anual, pero siguen recibiendo cargos mensuales. Solicitan confirmar el estado de la solicitud.
- producto: cambio a facturación anual
- accion: confirmar el estado de la solicitud de cambio a facturación anual y aplicarla

**Respuesta a puntuar**

- resumen: El usuario solicita confirmación sobre el estado de una solicitud de cambio de facturación de mensual a anual pendiente hace dos semanas.
- producto: plan de facturación
- accion: revisar el estado de la solicitud de cambio de facturación


---

## Elemento 44

**Ticket**

> Asunto: Sugerencia - modo oscuro en la app móvil
> 
> Hola equipo,
> 
> Solo quería comentar que sería genial si añadierais un modo oscuro a la aplicación móvil. Uso la app por la noche bastante a menudo y la pantalla en blanco cansa mucho la vista.
> 
> No es nada urgente, simplemente una idea que se me ocurrió y quería compartir. Por lo demás, la app funciona genial, la uso todos los días sin ningún problema.
> 
> Gracias por el trabajo que hacéis.
> 
> Javier R.

**Ground truth**

- resumen: El usuario sugiere añadir un modo oscuro a la aplicación móvil porque la pantalla blanca cansa la vista al usarla de noche. Aclara que no es urgente y que la app funciona bien
- producto: app móvil
- accion: estudiar la sugerencia del modo oscuro de la app

**Respuesta a puntuar**

- resumen: El usuario sugiere incorporar un modo oscuro a la aplicación móvil para reducir el cansancio visual al usarla de noche, aclarando que no es una petición urgente.
- producto: modo oscuro en app móvil
- accion: trasladar la sugerencia al equipo de producto para su valoración


---

## Elemento 45

**Ticket**

> Asunto: Cortes de conexión constantes con la VPN nueva
> 
> Buenas tardes,
> 
> Desde que migrasteis a la nueva VPN corporativa el lunes, perdemos la conexión con el servidor cada 10 o 15 minutos. Se reconecta sola al cabo de un rato, pero mientras tanto no podemos trabajar con los ficheros compartidos.
> 
> Le pasa a todo el equipo de contabilidad, no es solo mi ordenador. Antes de la migración no teníamos este problema.
> 
> Gracias,
> Roberto Sáez

**Ground truth**

- resumen: Tras la migración a la nueva VPN corporativa, la conexión con el servidor se corta cada 10 o 15 minutos y se restablece sola, impidiendo trabajar con los ficheros compartidos. Afecta a todo el equipo de contabilidad y no ocurría antes de la migración
- producto: VPN corporativa
- accion: estabilizar la conexión de la nueva VPN corporativa con el servidor

**Respuesta a puntuar**

- resumen: El equipo de contabilidad sufre cortes constantes en la conexión con la nueva VPN corporativa, impidiendo el trabajo con ficheros compartidos cada 10 o 15 minutos.
- producto: VPN corporativa
- accion: investigar los problemas de conexión con la nueva VPN


---

## Elemento 46

**Ticket**

> Asunto: La tablet de firmas se apaga sola
> 
> Buenas,
> 
> La tablet Samsung Galaxy Tab que usamos para que los clientes firmen la recepción de entregas se apaga sola varias veces al día, incluso con la batería por encima del 80%. Ya la hemos reiniciado y actualizado el sistema y sigue igual.
> 
> Esto nos está retrasando bastante las rutas de reparto porque tenemos que reiniciarla en plena calle.
> 
> Saludos,
> Manuel Torres

**Ground truth**

- resumen: La tablet Samsung Galaxy Tab usada para la firma de entregas se apaga sola varias veces al día incluso con más del 80 % de batería, y el fallo persiste tras reiniciarla y actualizar el sistema. Está retrasando las rutas de reparto
- producto: tablet Samsung Galaxy Tab
- accion: diagnosticar los apagados espontáneos de la tablet de firmas

**Respuesta a puntuar**

- resumen: La tablet Samsung Galaxy Tab se apaga sola varias veces al día, afectando las rutas de reparto. El problema persiste después de reiniciar y actualizar el sistema.
- producto: tablet
- accion: investigar causas del apagado inesperado de la tablet


---

## Elemento 47

**Ticket**

> Asunto: URGENTE - Caída total del servicio en producción
> 
> Esto es inaceptable. Llevamos más de 40 minutos con el servicio completamente caído en producción. Todos nuestros clientes están viendo un error 500 en la web y no podemos procesar ningún pedido.
> 
> Ya es la TERCERA vez este mes que pasa esto. Necesito una solución YA o vamos a tener que plantearnos seriamente cambiar de proveedor. Estamos perdiendo dinero cada minuto que esto sigue así.
> 
> Adjunto capturas de pantalla del error. Contactad conmigo por teléfono en cuanto veáis esto, es prioritario.
> 
> Roberto Fernández
> Director de Operaciones

**Ground truth**

- resumen: El servicio en producción lleva más de 40 minutos caído y los clientes ven un error 500, por lo que no se pueden procesar pedidos. Es la tercera caída del mes y se plantea cambiar de proveedor
- producto: servicio en producción
- accion: restablecer el servicio caído en producción

**Respuesta a puntuar**

- resumen: El servicio en producción está caído desde hace más de 40 minutos, mostrando un error 500 y afectando a la capacidad de procesar pedidos, con impacto crítico para la empresa.
- producto: aplicación web
- accion: investigar la causa del error 500 en la aplicación web


---

## Elemento 48

**Ticket**

> Asunto: Cuenta bloqueada, el enlace de desbloqueo no funciona
> 
> Hola,
> 
> Mi cuenta se bloqueó después de 3 intentos fallidos de inicio de sesión. Me llegó un correo con un enlace para desbloquearla, pero al hacer clic me lleva a una página de error 404.
> 
> Ya he probado desde el móvil y desde otro navegador y el resultado es el mismo. Necesito acceso urgente porque tengo una entrega hoy.
> 
> Gracias,
> Ana Belén Cortés

**Ground truth**

- resumen: La cuenta de la usuaria se bloqueó tras tres intentos fallidos de inicio de sesión y el enlace de desbloqueo recibido por correo lleva a una página de error 404, también desde el móvil y otro navegador. Necesita acceso hoy por una entrega
- producto: enlace de desbloqueo de cuenta
- accion: corregir el enlace de desbloqueo que devuelve un error 404 y restablecer el acceso

**Respuesta a puntuar**

- resumen: La usuaria informa de que su cuenta quedó bloqueada tras varios intentos fallidos de inicio de sesión y el enlace de desbloqueo enviado por correo da un error 404, algo que ha comprobado desde distintos dispositivos y navegadores; necesita recuperar el acceso con urgencia por una entrega prevista para hoy.
- producto: enlace de desbloqueo de cuenta
- accion: corregir el enlace de desbloqueo y restablecer el acceso de la usuaria


---

## Elemento 49

**Ticket**

> Asunto: La impresora de etiquetas imprime con rayas
> 
> Hola,
> 
> La impresora de etiquetas Zebra ZD420 ha empezado a imprimir con rayas horizontales en todas las etiquetas desde que actualizamos el driver la semana pasada. Hemos probado con etiquetas nuevas y limpiando el cabezal, y el problema sigue igual.
> 
> Necesitamos que quede resuelto pronto porque afecta a todo el etiquetado de salida de almacén.
> 
> Gracias,
> Rubén Antón

**Ground truth**

- resumen: Impresora Zebra ZD420 imprime con rayas horizontales desde la actualización del driver. Se han probado etiquetas nuevas y limpieza del cabezal sin solución. El problema afecta al etiquetado de salida de almacén y requiere una solución urgente.
- producto: impresora de etiquetas Zebra
- accion: reinstalar o volver temporalmente al driver anterior para confirmar si la actualización es la causa

**Respuesta a puntuar**

- resumen: La impresora Zebra ZD420 imprime con rayas horizontales desde la actualización del driver, afectando al etiquetado de salida de almacén. Se requiere solución inmediata.
- producto: impresora Zebra ZD420
- accion: revertir la actualización del driver de la impresora


---

## Elemento 50

**Ticket**

> Asunto: Duda sobre el IVA de la última factura
> 
> Buenas,
> 
> Revisando la última factura he visto que el IVA aplicado es distinto al de las facturas de meses anteriores, aunque el servicio contratado no ha cambiado. ¿Podríais explicarme a qué se debe la diferencia?
> 
> No es urgente, solo quiero entenderlo antes de pasarlo a contabilidad.
> 
> Gracias,
> Isabel Roldán

**Ground truth**

- resumen: El cliente ha observado que el IVA de la última factura es distinto al de meses anteriores sin que el servicio contratado haya cambiado y pide una explicación. No es urgente
- producto: IVA de la factura
- accion: explicar el motivo del cambio de IVA en la última factura

**Respuesta a puntuar**

- resumen: El usuario consulta sobre la diferencia en el IVA de la última factura en comparación con meses anteriores, aunque el servicio contratado no ha cambiado.
- producto: factura
- accion: explicar la diferencia en el IVA de la factura al usuario


---

## Elemento 51

**Ticket**

> Asunto: Duda sobre facturación
> 
> Buenos días,
> 
> Tengo una duda sobre mi última factura. Veo un cargo de 15€ adicionales que no reconozco, aparte de la cuota mensual habitual de 29€. ¿Podríais explicarme a qué corresponde ese cargo extra?
> 
> No es urgente, solo quiero entender el concepto antes de que se cargue en mi tarjeta a final de mes.
> 
> Gracias de antemano,
> Laura M.

**Ground truth**

- resumen: El cliente pregunta a qué corresponde un cargo adicional de 15 € que no reconoce en su última factura, además de la cuota mensual de 29 €. Quiere entenderlo antes de que se cargue en su tarjeta a final de mes
- producto: servicio de facturación
- accion: revisar la facturación y explicar al cliente

**Respuesta a puntuar**

- resumen: La usuaria consulta por un cargo adicional de 15€ en su última factura, no reconocido y distinto de la cuota mensual habitual de 29€, y pide que se le explique su origen antes de que se le cobre a fin de mes.
- producto: cargo adicional en factura
- accion: revisar el desglose de la factura y explicar a la usuaria el origen del cargo adicional de 15€


---

## Elemento 52

**Ticket**

> Asunto: Cambio a facturación anual pendiente
> 
> Hola,
> 
> Hace dos semanas solicitamos por correo el cambio de nuestra facturación de mensual a anual para aprovechar el descuento, y seguimos recibiendo el cargo mensual de siempre. ¿Podríais confirmarme el estado de esa solicitud?
> 
> Gracias,
> Nuria Campos

**Ground truth**

- resumen: Solicitaron hace dos semanas cambiar la facturación de mensual a anual, pero siguen recibiendo cargos mensuales. Solicitan confirmar el estado de la solicitud.
- producto: cambio a facturación anual
- accion: confirmar el estado de la solicitud de cambio a facturación anual y aplicarla

**Respuesta a puntuar**

- resumen: La clienta solicitó hace dos semanas el cambio de su facturación de mensual a anual para beneficiarse del descuento, pero sigue recibiendo el cargo mensual habitual y pide confirmación del estado de dicha solicitud.
- producto: cambio de plan de facturación
- accion: verificar el estado de la solicitud de cambio a facturación anual y aplicarla


---

## Elemento 53

**Ticket**

> Asunto: Error al exportar informes en PDF
> 
> Hola,
> 
> Cuando intento exportar cualquier informe a PDF desde el panel de analíticas, el archivo se descarga pero aparece en blanco, sin contenido. Antes funcionaba sin problema, empezó a fallar hace un par de días, creo que después de la última actualización.
> 
> Lo he probado con varios informes distintos y pasa siempre lo mismo. La exportación a Excel sí funciona bien, el problema es solo con el PDF.
> 
> Necesitaría que se solucionara pronto porque tengo que enviar estos informes a mi equipo cada semana.
> 
> Saludos,
> Carlos Vega

**Ground truth**

- resumen: La exportación de informes a PDF desde el panel de analíticas genera archivos en blanco desde hace un par de días, al parecer tras la última actualización; la exportación a Excel funciona. El usuario necesita resolverlo pronto porque envía estos informes a su equipo cada semana
- producto: exportación PDF
- accion: revisar la generación de PDF en el panel de analíticas

**Respuesta a puntuar**

- resumen: El usuario informa de que la exportación de informes a PDF desde el panel de analíticas genera archivos vacíos desde hace unos días, posiblemente tras la última actualización, y solicita una solución rápida porque debe enviar estos informes semanalmente a su equipo.
- producto: exportación de informes a PDF
- accion: investigar el fallo en la generación de PDF introducido tras la última actualización


---

## Elemento 54

**Ticket**

> Asunto: Consulta sobre integración con Slack
> 
> Hola equipo,
> 
> Estamos valorando contratar el plan Business y queríamos saber si la integración con Slack permite recibir notificaciones en canales específicos, o solo en mensajes directos. También nos gustaría saber si hay límite de usuarios para esa integración.
> 
> Somos un equipo de unas 25 personas y esto sería un factor importante para decidirnos.
> 
> Quedo a la espera de vuestra respuesta.
> 
> Un saludo,
> Equipo de Producto - Nébula Studios

**Ground truth**

- resumen: Un equipo de unas 25 personas, que valora contratar el plan Business, pregunta si la integración con Slack permite notificaciones en canales específicos o solo en mensajes directos, y si hay límite de usuarios. Es un factor importante para decidirse
- producto: integración Slack
- accion: informar de los canales a los que pueden llegar los mensajes y los límites del plan

**Respuesta a puntuar**

- resumen: Un equipo que evalúa contratar el plan Business pregunta si la integración con Slack permite notificaciones en canales específicos o solo en mensajes directos, y si existe un límite de usuarios para dicha integración, dato que consideran relevante por ser un equipo de unas 25 personas.
- producto: integración con Slack
- accion: responder sobre el alcance de las notificaciones y el límite de usuarios de la integración con Slack


---

## Elemento 55

**Ticket**

> Asunto: Consulta sobre integración con Slack
> 
> Hola equipo,
> 
> Estamos valorando contratar el plan Business y queríamos saber si la integración con Slack permite recibir notificaciones en canales específicos, o solo en mensajes directos. También nos gustaría saber si hay límite de usuarios para esa integración.
> 
> Somos un equipo de unas 25 personas y esto sería un factor importante para decidirnos.
> 
> Quedo a la espera de vuestra respuesta.
> 
> Un saludo,
> Equipo de Producto - Nébula Studios

**Ground truth**

- resumen: Un equipo de unas 25 personas, que valora contratar el plan Business, pregunta si la integración con Slack permite notificaciones en canales específicos o solo en mensajes directos, y si hay límite de usuarios. Es un factor importante para decidirse
- producto: integración Slack
- accion: informar de los canales a los que pueden llegar los mensajes y los límites del plan

**Respuesta a puntuar**

- resumen: El equipo de Nébula Studios consulta sobre la integración con Slack en el plan Business, preguntando si se pueden recibir notificaciones en canales específicos y si hay límite de usuarios para esta funcionalidad.
- producto: integración con Slack
- accion: informar sobre las características de la integración con Slack en el plan Business


---

## Elemento 56

**Ticket**

> Asunto: La app se cierra sola constantemente
> 
> Llevo dos días con la aplicación cerrándose sola cada pocos minutos, sobre todo cuando intento subir una foto o un documento. Es realmente frustrante porque pierdo el trabajo que estaba haciendo cada vez que pasa.
> 
> Tengo un iPhone 13 con la última versión de iOS y la app también actualizada a la última versión disponible. He probado a desinstalarla y volver a instalarla y sigue exactamente igual.
> 
> Esto me está afectando bastante porque uso la app a diario para el trabajo. Espero que podáis solucionarlo pronto.
> 
> Gracias,
> Isabel Ruiz

**Ground truth**

- resumen: La aplicación se cierra sola cada pocos minutos desde hace dos días, sobre todo al subir una foto o un documento, con pérdida del trabajo en curso. Ocurre en un iPhone 13 con iOS y app actualizados y persiste tras reinstalar
- producto: app móvil
- accion: diagnosticar el cierre inesperado de la app al subir archivos multimedia

**Respuesta a puntuar**

- resumen: La aplicación se cierra constantemente, especialmente al subir archivos, lo que afecta el trabajo diario del usuario.
- producto: aplicación móvil
- accion: investigar los errores de cierre inesperado en la aplicación móvil


---

## Elemento 57

**Ticket**

> Asunto: Dos años sin incidencias, enhorabuena
> 
> Hola,
> 
> Llevamos ya dos años usando la plataforma a diario y en todo este tiempo no hemos tenido ningún problema serio. Solo quería dejarlo constancia porque creo que estas cosas también hay que decirlas, no solo las quejas.
> 
> Gracias por el trabajo.
> 
> Un saludo,
> Carmen Delgado

**Ground truth**

- resumen: El cliente valora que lleva dos años usando la plataforma a diario sin problemas importantes. Y quiere dejar constancia de ello; también es justo reconocer lo que funciona bien, no solo señalar las quejas.
- producto: uso de la plataforma
- accion: agradecer el comentario y trasladarlo al equipo

**Respuesta a puntuar**

- resumen: El usuario expresa satisfacción por el funcionamiento continuo de la plataforma durante dos años sin problemas serios.
- producto: plataforma
- accion: agradecer la retroalimentación positiva


---

## Elemento 58

**Ticket**

> Asunto: No puedo acceder a mi cuenta desde ayer
> 
> Buenas,
> 
> Desde ayer por la tarde no consigo iniciar sesión en la plataforma. Cuando introduzco mi usuario y contraseña me sale un mensaje de "error de autenticación" aunque estoy seguro de que los datos son correctos, porque los tengo guardados en el gestor de contraseñas.
> 
> He probado a reiniciar el router y a usar otro navegador (Chrome y Firefox) y el problema persiste. Necesito entrar hoy mismo porque tengo que enviar un informe a un cliente y todo está en la plataforma.
> 
> Un saludo,
> Marta G.

**Ground truth**

- resumen: El usuario no puede iniciar sesión en la plataforma desde ayer: recibe un error de autenticación con credenciales correctas, aun tras reiniciar el router y cambiar de navegador. Necesita acceder hoy para enviar un informe a un cliente
- producto: inicio de sesión
- accion: investigar por qué la autenticación de la cuenta falla con credenciales correctas

**Respuesta a puntuar**

- resumen: Marta G. no puede iniciar sesión en la plataforma desde ayer por la tarde y recibe un mensaje de error de autenticación, necesita acceso hoy mismo para enviar un informe a un cliente.
- producto: iniciar sesión
- accion: revisar los permisos de acceso de Marta G.


---

## Elemento 59

**Ticket**

> Asunto: Duda sobre facturación
> 
> Buenos días,
> 
> Tengo una duda sobre mi última factura. Veo un cargo de 15€ adicionales que no reconozco, aparte de la cuota mensual habitual de 29€. ¿Podríais explicarme a qué corresponde ese cargo extra?
> 
> No es urgente, solo quiero entender el concepto antes de que se cargue en mi tarjeta a final de mes.
> 
> Gracias de antemano,
> Laura M.

**Ground truth**

- resumen: El cliente pregunta a qué corresponde un cargo adicional de 15 € que no reconoce en su última factura, además de la cuota mensual de 29 €. Quiere entenderlo antes de que se cargue en su tarjeta a final de mes
- producto: servicio de facturación
- accion: revisar la facturación y explicar al cliente

**Respuesta a puntuar**

- resumen: El usuario solicita aclaración sobre un cargo adicional de 15€ en su factura mensual antes de que se cargue en su tarjeta a final de mes.
- producto: factura
- accion: explicar el cargo adicional en la factura al usuario


---

## Elemento 60

**Ticket**

> Asunto: El chat en directo no carga en Safari
> 
> Hola,
> 
> El widget de chat en directo de vuestra web no llega a cargar cuando lo abrimos desde Safari en Mac, se queda con el círculo girando indefinidamente. En Chrome, en el mismo ordenador, funciona sin ningún problema.
> 
> Lo hemos probado en dos Mac distintos con el mismo resultado.
> 
> Un saludo,
> Diego Prados

**Ground truth**

- resumen: El chat en directo de la web se queda cargando indefinidamente en Safari sobre Mac, en dos equipos distintos, mientras que en Chrome funciona sin problema
- producto: chat en directo
- accion: provocar el fallo de carga del chat en directo en Safari para Mac

**Respuesta a puntuar**

- resumen: El usuario informa de que el widget de chat en directo no carga en Safari en Mac, quedándose con el indicador de carga girando indefinidamente, mientras que en Chrome funciona correctamente en el mismo equipo; el problema se ha confirmado en dos Mac distintos.
- producto: widget de chat en directo
- accion: reproducir el fallo del widget de chat en directo en Safari para Mac
