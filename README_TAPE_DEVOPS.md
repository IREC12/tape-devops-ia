# Tape DevOps IA — extensión académica

Esta extensión conserva el código Go de [Docker Labs Tape](https://github.com/docker/labs-tape) y añade automatización para un repositorio propio. No es una versión oficial de Docker.

## Componentes

- `tools/ai_devops.py`: consulta metadatos públicos de GitHub mediante REST y llama a Gemini. Modo consultivo, nueve áreas DevOps. Genera Markdown y JSON; no modifica GitHub ni publica nada.
- `tools/generar_dashboard.py` + `dashboard/`: instantánea estática de ejecuciones y releases, con enlaces a evidencia. No es monitoreo en tiempo real. El modo `--offline` indica explícitamente que no hay datos.
- `tools/verify_oci.py`: comprueba digests, capas, contenido extraído, atestaciones y referencias por digest de un paquete real en registry de prueba local. No autentica firmas.
- `tests_ai/`: pruebas unitarias locales; las APIs externas se sustituyen mediante mocks para estas pruebas. Una ejecución de unittest no es una inferencia real.
- `.github/workflows/tape-*.yml`: CI, seguridad, CD, IA, inspector GHCR, Pages, release y ciclo OCI real.
- `tape-devops/Dockerfile`: imagen de la CLI con certificados CA. El Dockerfile upstream queda intacto.
- `examples/tape-local/deployment.yaml`: fixture de aplicación para un registry temporal del runner.

## Verificación

```sh
python -m unittest discover -s tests_ai -v
python tools/generar_dashboard.py --offline --out _site
python -m http.server 8000 --directory _site
```

La suite Go original completa se conserva como workflow independiente de ejecución manual (`tape-full-suite.yml`), para evitar repetir automáticamente consultas externas conocidas como problemáticas. CI local ejecuta también el ciclo OCI real como prueba de regresión. La validación local selecciona explícitamente `manifest/loader`, `manifest/image`, `manifest/imagescanner` y `attest/vcs/git`, además de `go vet` y las pruebas Python. Las cinco familias externas (Registry, Packager, Updater, ImageResover, ImageCopier) quedan fuera del alcance local, no se eliminan. CD y Releases comparten este control, requieren ejecución manual y reconocimiento explícito del riesgo: las vulnerabilidades detectadas siguen pendientes y la distribución debe limitarse a un entorno académico controlado, no productivo. Los workflows activos utilizan Go 1.26.11. La compilacion utiliza dependencias vendorizadas. Persiste una incompatibilidad de go mod tidy con las pruebas externas de Flux OCI. La compilación en CI precede a las pruebas para conservar el binario incluso si estas fallan.

El ciclo OCI usa un registry HTTP temporal enlazado únicamente a loopback y una imagen de prueba real, generada por `tape-devops/cmd/fixture` con las librerías originales ya vendorizadas. La imagen contiene un archivo de texto, no es una aplicación ejecutable. Los cuatro comandos de la CLI Go se ejecutan realmente; se verifican digests, manifiestos recuperados y atestaciones. No hay dependencia de Tekton, Flux ni Docker Hub para este ciclo. El inspector y la prueba de humo CD también usan esta imagen local. Se corrigieron dos defectos heredados: rutas absolutas y tratamiento de imágenes con manifiesto individual. La suite original y su historial se conservan.

## Configuración remota

El repositorio debe ser público para los datos de IA y Pages. GitHub genera `GITHUB_TOKEN`; no se necesita un PAT para los workflows. Configura el secreto `GEMINI_API_KEY` y, si es necesario, la variable de Actions `GEMINI_MODEL` con un ID accesible de Gemini que admita `generateContent` y salida JSON. Si no se especifica, el asistente consulta los modelos disponibles para esa clave y selecciona un Flash estable de texto. No guardes claves en código, logs, capturas o commits.

Todos los resultados de los workflows requieren comprobar una ejecución real. Una imagen almacenada en GHCR no equivale a un despliegue Kubernetes; el ciclo OCI utiliza un registry temporal y la imagen GHCR contiene la CLI. Los artefactos del ciclo local no permanecen en ese registry una vez termina el runner; se conservan evidencias en Actions.

Fuentes: https://github.com/docker/labs-tape • https://docs.github.com/en/actions • https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages • https://ai.google.dev/api/generate-content
