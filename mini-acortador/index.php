<?php
/**
 * mini-acortador: acortador de links en UN solo archivo PHP, sin base de datos.
 * Guarda los links en un archivo JSON y cuenta los clics de cada uno.
 *
 * Probar en local:   php -S localhost:8000 index.php
 * En un hosting:     sube index.php y .htaccess (Apache) a la carpeta pública.
 *
 * Cambia la CLAVE antes de subirlo: es la que pide para crear links nuevos.
 */

const CLAVE = 'cambia-esta-clave';
const ARCHIVO = __DIR__ . '/links.json';
const LARGO_CODIGO = 5;
date_default_timezone_set('America/Santiago');

// --------------------------------------------------------------------------
function cargar(): array {
    if (!is_file(ARCHIVO)) return [];
    $datos = json_decode((string) file_get_contents(ARCHIVO), true);
    return is_array($datos) ? $datos : [];
}

function guardar(array $links): void {
    // Escritura atómica: se escribe a un temporal y se renombra
    $tmp = ARCHIVO . '.tmp';
    file_put_contents($tmp, json_encode($links, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE), LOCK_EX);
    rename($tmp, ARCHIVO);
}

function nuevo_codigo(array $links): string {
    $alfabeto = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // sin 0/O ni 1/l
    do {
        $codigo = '';
        for ($i = 0; $i < LARGO_CODIGO; $i++) $codigo .= $alfabeto[random_int(0, strlen($alfabeto) - 1)];
    } while (isset($links[$codigo]));
    return $codigo;
}

function base_url(): string {
    $https = (!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off') || ($_SERVER['SERVER_PORT'] ?? '') == 443;
    $dir = rtrim(str_replace('\\', '/', dirname($_SERVER['SCRIPT_NAME'])), '/');
    return ($https ? 'https' : 'http') . '://' . $_SERVER['HTTP_HOST'] . $dir . '/';
}

function e(string $s): string { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8'); }

// --------------------------------------------------------------------------
$ruta = trim(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH), '/');
$base_dir = trim(dirname($_SERVER['SCRIPT_NAME']), '/');
if ($base_dir !== '' && str_starts_with($ruta, $base_dir)) $ruta = trim(substr($ruta, strlen($base_dir)), '/');
if ($ruta === 'index.php') $ruta = '';

// No exponer el archivo de datos si el servidor lo deja pasar
if ($ruta === 'links.json') { http_response_code(403); exit; }

// Redirección: /abc12
if ($ruta !== '' && preg_match('/^[A-Za-z0-9_-]{1,40}$/', $ruta)) {
    $links = cargar();
    if (isset($links[$ruta])) {
        $links[$ruta]['clics']++;
        $links[$ruta]['ultimo_clic'] = date('c');
        guardar($links);
        header('Location: ' . $links[$ruta]['url'], true, 302);
        exit;
    }
    http_response_code(404);
}

$mensaje = null;
$error = null;
$links = cargar();

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $url = trim($_POST['url'] ?? '');
    $alias = trim($_POST['alias'] ?? '');
    if (!hash_equals(CLAVE, (string) ($_POST['clave'] ?? ''))) {
        $error = 'Clave incorrecta.';
    } elseif (!filter_var($url, FILTER_VALIDATE_URL) || !preg_match('#^https?://#i', $url)) {
        $error = 'El link tiene que empezar con http:// o https://';
    } elseif ($alias !== '' && !preg_match('/^[A-Za-z0-9_-]{2,40}$/', $alias)) {
        $error = 'El alias solo puede tener letras, números, - y _ (2 a 40 caracteres).';
    } elseif ($alias !== '' && isset($links[$alias])) {
        $error = "El alias \"$alias\" ya está usado.";
    } else {
        $codigo = $alias !== '' ? $alias : nuevo_codigo($links);
        $links[$codigo] = ['url' => $url, 'creado' => date('c'), 'clics' => 0, 'ultimo_clic' => null];
        guardar($links);
        $mensaje = base_url() . $codigo;
    }
}

$ver_lista = hash_equals(CLAVE, (string) ($_GET['clave'] ?? $_POST['clave'] ?? ''));
uasort($links, fn($a, $b) => $b['clics'] <=> $a['clics']);
?>
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Acortador</title>
<style>
  body { font-family: system-ui, sans-serif; background:#0f172a; color:#e2e8f0; margin:0; padding:30px 16px; }
  .box { max-width:620px; margin:auto; }
  h1 { margin-top:0 } input { width:100%; box-sizing:border-box; padding:12px; margin:6px 0; border-radius:10px;
  border:1px solid #334155; background:#1e293b; color:#fff; font-size:16px; }
  .row { display:flex; gap:8px } button { padding:12px 18px; border:none; border-radius:10px; background:#6366f1;
  color:#fff; font-size:16px; cursor:pointer; margin-top:6px; } .ok { background:#14532d; padding:12px; border-radius:10px; }
  .err { background:#7f1d1d; padding:12px; border-radius:10px; } a { color:#a5b4fc; }
  table { width:100%; border-collapse:collapse; margin-top:24px; font-size:14px; }
  td, th { padding:8px; border-bottom:1px solid #1e293b; text-align:left; word-break:break-all; }
</style>
</head>
<body><div class="box">
  <h1>🔗 Acortador</h1>
  <?php if (CLAVE === 'cambia-esta-clave'): ?><p class="err">⚠ Todavía estás usando la clave de ejemplo. Cámbiala en index.php antes de publicarlo.</p><?php endif; ?>
  <?php if (http_response_code() === 404): ?><p class="err">Ese link no existe.</p><?php endif; ?>
  <?php if ($mensaje): ?>
    <p class="ok">Listo: <a href="<?= e($mensaje) ?>"><?= e($mensaje) ?></a>
      <button onclick="navigator.clipboard.writeText('<?= e($mensaje) ?>');this.textContent='¡Copiado!'">Copiar</button></p>
  <?php endif; ?>
  <?php if ($error): ?><p class="err"><?= e($error) ?></p><?php endif; ?>
  <form method="post">
    <input name="url" placeholder="https://un-link-muy-largo.com/..." required value="<?= e($error ? ($_POST['url'] ?? '') : '') ?>">
    <div class="row">
      <input name="alias" placeholder="Alias (opcional), ej: cv">
      <input name="clave" type="password" placeholder="Clave" required value="<?= e($_POST['clave'] ?? '') ?>">
    </div>
    <button>Acortar</button>
  </form>

  <?php if ($ver_lista && $links): ?>
  <table>
    <tr><th>Link</th><th>Destino</th><th>Clics</th></tr>
    <?php foreach ($links as $codigo => $l): ?>
      <tr><td><a href="<?= e(base_url() . $codigo) ?>">/<?= e($codigo) ?></a></td>
          <td><?= e(mb_strimwidth($l['url'], 0, 60, '…')) ?></td><td><?= (int) $l['clics'] ?></td></tr>
    <?php endforeach; ?>
  </table>
  <?php endif; ?>
</div></body>
</html>
