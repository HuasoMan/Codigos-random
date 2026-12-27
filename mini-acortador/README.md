# mini-acortador 🔗

Acortador de links tipo bit.ly en **un solo archivo PHP**, sin base de datos. Sirve para tener links propios cortos y bonitos (`tusitio.cl/cv`, `tusitio.cl/portafolio`) y ver cuántas veces les hicieron clic.

- Crea links con código al azar (`/k3Fq9`) o con el alias que elijas (`/cv`).
- Cuenta los clics de cada link y guarda la fecha del último.
- Para crear links pide una clave, así nadie más puede usar tu acortador.
- Los datos se guardan en `links.json`, con escritura atómica para que no se corrompa.

## Probarlo en tu PC

```bash
php -S localhost:8000 index.php
```

Abre http://localhost:8000. Para ver la lista de links con sus clics, entra a `http://localhost:8000/?clave=TU_CLAVE`.

## Subirlo a un hosting

1. Cambia la constante `CLAVE` al principio de `index.php`.
2. Sube `index.php` y `.htaccess` a la carpeta pública de cualquier hosting con PHP 8 y Apache. Los hostings baratos casi siempre lo tienen.
3. La carpeta tiene que tener permiso de escritura para que se pueda crear `links.json`.

El `.htaccess` hace que `/cv` funcione y bloquea el acceso directo a `links.json`. Si usas Nginx, agrega `try_files $uri /index.php;` en la configuración.
