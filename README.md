# ABOGADOS DEL DIABLO | BECAS IA — PRO
Plataforma académica de análisis jurídico, gestión simulada de becas y auditoría.

## Instalación local
1. Instalar Python 3.10 o superior.
2. Abrir terminal en esta carpeta.
3. Ejecutar `pip install -r requirements.txt`.
4. Ejecutar `streamlit run app.py`.
5. En el primer acceso, crear el usuario administrador. No hay credenciales predefinidas.

## Despliegue en Streamlit Community Cloud
- Repository: tu repositorio GitHub.
- Branch: `main`.
- Main file path: `app.py`.
- Dependencies: `requirements.txt`.

## Módulos
Panel ejecutivo; 120 expedientes ficticios con historial; ficha individual y revisión humana; matriz de puntuación y sensibilidad; auditoría de equidad; reclamos y rectificación; incidentes y privacidad; comité y conflictos; matriz normativa; bitácora; administración de usuarios; dictamen integral.

## Datos y límites
Todos los postulantes son ficticios. La fórmula de puntaje es una construcción didáctica y no representa el algoritmo real del proveedor. El caso no informa pesos ni reglas exactas, por lo que la aplicación no los inventa como hechos probados.

SQLite es adecuado para demostración local. En Streamlit Community Cloud, el almacenamiento local puede reiniciarse o no ser persistente. Para producción se requiere base de datos gestionada, secretos fuera del repositorio, HTTPS, copias de seguridad, controles de autorización en servidor, auditoría protegida contra alteración, pruebas y evaluación de seguridad independiente.

La bitácora actual es demostrativa y no inmutable. El control de roles del prototipo es funcional para el ejercicio, pero requiere revisión de seguridad antes de cualquier uso real. No cargue datos personales reales ni documentación sensible.

## Marco de referencia
- D.S. 1433, Reglamento General de Universidades Privadas, art. 16.
- Reglamento Estudiantil y Reglamento de Becas UNIFRANZ: verificar versión vigente aprobada.
- PISI AGETIC SEG-001, controles de administración de accesos y gestión de incidentes.
- Lineamientos y estándares de desarrollo de software CTIC-EPB, apartado 5.1.6 sobre logs.
Los documentos PISI/CTIC-EPB se usan como referencia técnica académica; su inclusión no implica certificación ni declaración de aplicabilidad jurídica automática a una universidad privada.

## Uso
Este producto es una simulación académica. No adjudica becas reales ni sustituye el criterio del comité, el debido proceso o el asesoramiento jurídico.
