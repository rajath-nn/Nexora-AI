/**
 * NEXORA AI — Three.js hero visualization.
 *
 * A glowing commerce-data sphere: ~1,200 additive points distributed on a
 * sphere (indigo → cyan → teal), an inner wireframe icosahedron, a tilted
 * orbit ring with three travelling satellites. Mouse parallax + slow
 * auto-rotation, scroll-linked spin via the shared scroll position.
 *
 * Robustness rules:
 * - Three.js is loaded lazily from CDN; any failure leaves the CSS aurora
 *   hero intact (canvas simply stays transparent).
 * - Rendering pauses when the canvas is off-screen or the tab is hidden.
 * - prefers-reduced-motion renders a single static frame.
 * - destroyHero3D() disposes geometries/materials/renderer (called on route
 *   change from router.js) so WebGL contexts never leak across views.
 */

const THREE_CDN =
  'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';
const LOAD_TIMEOUT_MS = 8000;

let threeModulePromise = null;
let activeScene = null;

function loadThree() {
  if (!threeModulePromise) {
    threeModulePromise = Promise.race([
      import(/* @vite-ignore */ THREE_CDN),
      new Promise((_, reject) =>
        window.setTimeout(() => reject(new Error('Three.js CDN timeout')), LOAD_TIMEOUT_MS)
      ),
    ]).catch((err) => {
      threeModulePromise = null;
      throw err;
    });
  }
  return threeModulePromise;
}

function prefersReducedMotion() {
  return Boolean(
    typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  );
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

export async function initHero3D(canvas) {
  if (!canvas || typeof window === 'undefined') return false;
  if (activeScene) destroyHero3D();

  let THREE;
  try {
    THREE = await loadThree();
  } catch {
    return false; // CSS aurora fallback remains visible
  }
  if (!canvas.isConnected) return false;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'low-power',
    });
  } catch {
    return false; // WebGL unavailable — aurora fallback
  }

  // 1.5 cap: full 2x DPR quadruples hero fill cost for a barely-visible gain
  // on additive glowing points (competes with scroll paint otherwise).
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
  // On the optical axis + lookAt(origin): the sphere must sit dead-center.
  // (A raised camera without lookAt shifts the whole scene downward.)
  camera.position.set(0, 0, 6.4);
  camera.lookAt(0, 0, 0);

  const group = new THREE.Group();
  scene.add(group);

  // --- Particle sphere -------------------------------------------------------
  const POINT_COUNT = 1200;
  const positions = new Float32Array(POINT_COUNT * 3);
  const colors = new Float32Array(POINT_COUNT * 3);
  const cIndigo = new THREE.Color(0x7a73ff);
  const cCyan = new THREE.Color(0x38bdf8);
  const cTeal = new THREE.Color(0x2dd4bf);
  const tmpColor = new THREE.Color();

  for (let i = 0; i < POINT_COUNT; i += 1) {
    // Fibonacci sphere distribution: even coverage, no clumping at poles.
    const phi = Math.acos(1 - (2 * (i + 0.5)) / POINT_COUNT);
    const theta = Math.PI * (1 + Math.sqrt(5)) * i;
    const radius = 2.15 + (Math.sin(i * 12.9898) * 43758.5453 % 1) * 0.12;
    const x = radius * Math.sin(phi) * Math.cos(theta);
    const y = radius * Math.cos(phi);
    const z = radius * Math.sin(phi) * Math.sin(theta);
    positions[i * 3] = x;
    positions[i * 3 + 1] = y;
    positions[i * 3 + 2] = z;

    const t = (y / radius + 1) / 2; // 0 bottom → 1 top
    if (t < 0.5) tmpColor.copy(cTeal).lerp(cCyan, t * 2);
    else tmpColor.copy(cCyan).lerp(cIndigo, (t - 0.5) * 2);
    colors[i * 3] = tmpColor.r;
    colors[i * 3 + 1] = tmpColor.g;
    colors[i * 3 + 2] = tmpColor.b;
  }

  const sphereGeo = new THREE.BufferGeometry();
  sphereGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  sphereGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const sphereMat = new THREE.PointsMaterial({
    size: 0.06,
    vertexColors: true,
    transparent: true,
    opacity: 0.82,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    sizeAttenuation: true,
  });
  const sphere = new THREE.Points(sphereGeo, sphereMat);
  group.add(sphere);

  // --- Inner wireframe core ---------------------------------------------------
  const coreGeo = new THREE.IcosahedronGeometry(1.15, 1);
  const coreMat = new THREE.MeshBasicMaterial({
    color: 0x8e88ff,
    wireframe: true,
    transparent: true,
    opacity: 0.32,
  });
  const core = new THREE.Mesh(coreGeo, coreMat);
  group.add(core);

  const innerGeo = new THREE.IcosahedronGeometry(0.62, 0);
  const innerMat = new THREE.MeshBasicMaterial({
    color: 0x38bdf8,
    wireframe: true,
    transparent: true,
    opacity: 0.5,
  });
  const inner = new THREE.Mesh(innerGeo, innerMat);
  group.add(inner);

  // --- Orbit ring + satellites -------------------------------------------------
  const ringGroup = new THREE.Group();
  ringGroup.rotation.x = Math.PI * 0.38;
  ringGroup.rotation.z = 0.35;
  group.add(ringGroup);

  const ringGeo = new THREE.TorusGeometry(2.85, 0.008, 8, 180);
  const ringMat = new THREE.MeshBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.45,
  });
  ringGroup.add(new THREE.Mesh(ringGeo, ringMat));

  const satelliteGeo = new THREE.SphereGeometry(0.055, 12, 12);
  const satelliteColors = [0x7a73ff, 0x38bdf8, 0x2dd4bf];
  const satellites = satelliteColors.map((hex) => {
    const mat = new THREE.MeshBasicMaterial({ color: hex });
    const mesh = new THREE.Mesh(satelliteGeo, mat);
    ringGroup.add(mesh);
    return mesh;
  });

  // --- Sizing ------------------------------------------------------------------
  const resize = () => {
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // Fit the whole orbit ring (radius 2.85 + satellite size + margin) inside
    // the frustum on BOTH axes, so nothing is cropped top/bottom/left/right
    // at tall or narrow canvas aspects. Camera stays on-axis → centered.
    const fitRadius = 3.05;
    const halfFovTan = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const distForHeight = fitRadius / halfFovTan;
    const distForWidth = fitRadius / (halfFovTan * camera.aspect);
    camera.position.set(0, 0, Math.max(distForHeight, distForWidth));
    camera.lookAt(0, 0, 0);
    camera.updateProjectionMatrix();
  };
  resize();

  // --- Interaction state ---------------------------------------------------------
  const reduced = prefersReducedMotion();
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  let scrollY = 0;
  let visible = true;
  let rafId = 0;
  let disposed = false;

  const onPointerMove = (evt) => {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    pointer.tx = ((evt.clientX - rect.left) / rect.width - 0.5) * 2;
    pointer.ty = ((evt.clientY - rect.top) / rect.height - 0.5) * 2;
  };
  const onScroll = () => {
    scrollY = window.scrollY || 0;
  };
  const onVisibility = () => {
    if (document.hidden) cancelAnimationFrame(rafId);
    else if (visible && !disposed && !reduced) startLoop();
  };

  if (!reduced) {
    window.addEventListener('pointermove', onPointerMove, { passive: true });
    window.addEventListener('scroll', onScroll, { passive: true, capture: true });
    document.addEventListener('visibilitychange', onVisibility);
  }

  const visibilityObserver =
    typeof IntersectionObserver !== 'undefined'
      ? new IntersectionObserver(
          (entries) => {
            visible = entries.some((e) => e.isIntersecting);
            if (!visible) cancelAnimationFrame(rafId);
            else if (!disposed && !reduced && !document.hidden) startLoop();
          },
          { threshold: 0.05 }
        )
      : null;
  visibilityObserver?.observe(canvas);

  const resizeObserver =
    typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null;
  resizeObserver?.observe(canvas);

  const clock = new THREE.Clock();

  function renderFrame() {
    const elapsed = clock.getElapsedTime();
    pointer.x = lerp(pointer.x, pointer.tx, 0.045);
    pointer.y = lerp(pointer.y, pointer.ty, 0.045);

    group.rotation.y = elapsed * 0.12 + pointer.x * 0.35 + scrollY * 0.0006;
    group.rotation.x = pointer.y * 0.22 + Math.sin(elapsed * 0.3) * 0.04;
    core.rotation.y = -elapsed * 0.18;
    core.rotation.x = elapsed * 0.07;
    inner.rotation.y = elapsed * 0.3;
    inner.rotation.z = elapsed * 0.12;

    satellites.forEach((mesh, i) => {
      const angle = elapsed * (0.45 + i * 0.09) + (i * Math.PI * 2) / satellites.length;
      mesh.position.set(Math.cos(angle) * 2.85, Math.sin(angle) * 2.85, 0);
    });

    // Resting position is the exact canvas center; only pointer parallax
    // (and a barely-perceptible bob) moves it from there.
    group.position.x = pointer.x * 0.18;
    group.position.y = -pointer.y * 0.12 + Math.sin(elapsed * 0.6) * 0.015;

    renderer.render(scene, camera);
  }

  function startLoop() {
    cancelAnimationFrame(rafId);
    let lastRenderMs = 0;
    const tick = () => {
      if (disposed || document.hidden || !visible) return;
      // Render at ~30fps: slow rotation/parallax is indistinguishable, and
      // the freed GPU/compositor budget keeps scrolling silky.
      const now = performance.now();
      if (now - lastRenderMs >= 33) {
        lastRenderMs = now;
        renderFrame();
      }
      rafId = window.requestAnimationFrame(tick);
    };
    rafId = window.requestAnimationFrame(tick);
  }

  if (reduced) {
    renderFrame(); // one static frame, then rest
  } else {
    startLoop();
  }

  activeScene = {
    dispose() {
      disposed = true;
      cancelAnimationFrame(rafId);
      visibilityObserver?.disconnect();
      resizeObserver?.disconnect();
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('scroll', onScroll, { capture: true });
      document.removeEventListener('visibilitychange', onVisibility);
      scene.traverse((obj) => {
        obj.geometry?.dispose?.();
        const mat = obj.material;
        if (Array.isArray(mat)) mat.forEach((m) => m.dispose?.());
        else mat?.dispose?.();
      });
      renderer.dispose();
      renderer.forceContextLoss?.();
      if (activeScene === this) activeScene = null;
    },
  };

  return true;
}

export function destroyHero3D() {
  try {
    activeScene?.dispose();
  } catch {
    // Already torn down — safe to ignore
  }
  activeScene = null;
}
