/**
 * Efecto cinematográfico de ALIA:
 * Expande un punto de luz blanca ultra-rápido desde el punto exacto de clic del ratón
 * (o desde el centro del botón de acceso si fue activado con la tecla Enter),
 * desvaneciendo la interfaz de login antes de dar ingreso a la aplicación.
 */
export function playLoginExpansionTransition(coords = {}) {
  return new Promise((resolve) => {
    // Si el usuario prefiere movimiento reducido, transición ultra-breve
    const prefersReducedMotion =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // Duración calibrada para apreciar el nacimiento del punto y su expansión estética
    const DURATION_MS = prefersReducedMotion ? 250 : 850;

    const x =
      typeof coords.x === 'number' && !Number.isNaN(coords.x)
        ? coords.x
        : typeof window !== 'undefined'
        ? window.innerWidth / 2
        : 500;

    const y =
      typeof coords.y === 'number' && !Number.isNaN(coords.y)
        ? coords.y
        : typeof window !== 'undefined'
        ? window.innerHeight / 2
        : 500;

    const viewportW = typeof window !== 'undefined' ? window.innerWidth : 1920;
    const viewportH = typeof window !== 'undefined' ? window.innerHeight : 1080;

    // Distancia máxima al vértice más lejano de la pantalla
    const maxDist = Math.hypot(
      Math.max(x, viewportW - x),
      Math.max(y, viewportH - y)
    );
    const finalRadius = Math.ceil(maxDist * 1.15);

    // Contenedor overlay global
    const overlay = document.createElement('div');
    overlay.className = 'alia-login-expansion-overlay';
    overlay.setAttribute('aria-hidden', 'true');

    // Círculo blanco que nace del punto (x, y) y se expande
    const circle = document.createElement('div');
    circle.className = 'alia-login-expansion-circle';
    circle.style.left = `${x}px`;
    circle.style.top = `${y}px`;
    circle.style.setProperty('--final-radius', `${finalRadius}px`);

    overlay.appendChild(circle);
    document.body.appendChild(overlay);

    // Forzar reflow para asegurar el punto de origen inicial en scale(0.001)
    void circle.offsetWidth;

    // Disparar la expansión cinematográfica
    circle.classList.add('is-expanding');

    // Cuando el círculo cubre la pantalla al 100% (~850ms), resolver para dar ingreso
    setTimeout(() => {
      resolve();

      // Desvanecer el velo blanco de forma limpia sobre el dashboard cargado
      requestAnimationFrame(() => {
        overlay.classList.add('is-fading-out');
        setTimeout(() => {
          overlay.remove();
        }, 480);
      });
    }, DURATION_MS);
  });
}
