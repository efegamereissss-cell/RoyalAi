// Royal AI — site etkileşimleri + three.js sahneleri
import * as THREE from "three";

/* ================================================================ */
/*  1) Navigasyon, yıl, reveal animasyonları                         */
/* ================================================================ */
const nav = document.getElementById("nav");
const onScroll = () => nav && nav.classList.toggle("scrolled", window.scrollY > 12);
window.addEventListener("scroll", onScroll, { passive: true });
onScroll();

const yearEl = document.getElementById("year");
if (yearEl) yearEl.textContent = String(new Date().getFullYear());

const io = new IntersectionObserver(
  (entries) => {
    for (const e of entries) {
      if (e.isIntersecting) {
        e.target.classList.add("in");
        io.unobserve(e.target);
      }
    }
  },
  { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
);
document.querySelectorAll(".reveal").forEach((el, i) => {
  el.style.transitionDelay = `${Math.min(i * 55, 320)}ms`;
  io.observe(el);
});

/* 3D tilt — kartlar */
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if (!reduceMotion && window.matchMedia("(pointer: fine)").matches) {
  document.querySelectorAll(".tilt").forEach((card) => {
    card.addEventListener("pointermove", (ev) => {
      const r = card.getBoundingClientRect();
      const px = (ev.clientX - r.left) / r.width - 0.5;
      const py = (ev.clientY - r.top) / r.height - 0.5;
      card.style.transform = `perspective(900px) rotateY(${px * 7}deg) rotateX(${-py * 7}deg) translateY(-3px)`;
    });
    card.addEventListener("pointerleave", () => {
      card.style.transform = "";
    });
  });
}

/* İndirme bağlantıları — sürüm bilgisini sunucudan al */
fetch("/version.json", { cache: "no-store" })
  .then((r) => (r.ok ? r.json() : null))
  .then((v) => {
    if (!v) return;
    const ver = document.getElementById("dl-version");
    const size = document.getElementById("dl-size");
    if (ver && v.version) ver.textContent = "v" + v.version;
    if (size && v.size) size.textContent = v.size;
    // indirme bağlantıları: version.json'daki güncel dosya adresi
    if (v.file) {
      document.querySelectorAll("[data-download]").forEach((a) => {
        a.setAttribute("href", v.file);
        a.setAttribute("rel", "noopener");
      });
    }
  })
  .catch(() => {});

/* İndirme tıklaması: dosya yoksa kullanıcıyı sessiz bırakma */
document.querySelectorAll("[data-download]").forEach((a) => {
  a.addEventListener("click", async (e) => {
    const url = a.getAttribute("href");
    if (!url || url.startsWith("/downloads/")) return; // yerel kopya varsa normal indir
    e.preventDefault();
    a.classList.add("loading");
    try {
      const res = await fetch(url, { method: "HEAD", redirect: "follow" });
      if (res.ok) {
        window.location.href = url;
      } else {
        window.open(url, "_blank", "noopener");
      }
    } catch {
      window.location.href = url;
    } finally {
      a.classList.remove("loading");
    }
  });
});

/* ================================================================ */
/*  2) Arka plan: parçacık alanı (hero)                              */
/* ================================================================ */
(function starfield() {
  const canvas = document.getElementById("bg-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let w = 0, h = 0, dpr = 1;
  const stars = [];
  const COUNT = 130;

  const resize = () => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth;
    h = canvas.clientHeight;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };

  const seed = () => {
    stars.length = 0;
    for (let i = 0; i < COUNT; i++) {
      stars.push({
        x: Math.random() * w,
        y: Math.random() * h,
        z: Math.random() * 0.85 + 0.15,
        r: Math.random() * 1.5 + 0.4,
        vy: Math.random() * 0.16 + 0.03,
        tw: Math.random() * Math.PI * 2,
      });
    }
  };

  resize();
  seed();
  window.addEventListener("resize", () => {
    resize();
    seed();
  });

  const palette = ["rgba(156,139,255,", "rgba(231,193,104,", "rgba(255,255,255,"];

  const draw = (t) => {
    ctx.clearRect(0, 0, w, h);
    for (const s of stars) {
      s.y -= s.vy * s.z;
      if (s.y < -4) {
        s.y = h + 4;
        s.x = Math.random() * w;
      }
      const alpha = (0.25 + 0.55 * Math.abs(Math.sin(t * 0.0009 + s.tw))) * s.z;
      const color = palette[Math.floor(s.tw * 3) % palette.length];
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r * s.z, 0, Math.PI * 2);
      ctx.fillStyle = color + alpha.toFixed(3) + ")";
      ctx.fill();
    }
    requestAnimationFrame(draw);
  };
  requestAnimationFrame(draw);
})();

/* ================================================================ */
/*  3) three.js — hero sahnesi: tel kafes küre + yörünge halkaları   */
/* ================================================================ */
(function heroScene() {
  const canvas = document.getElementById("scene");
  if (!canvas) return;

  const stage = canvas.parentElement;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
  camera.position.set(0, 0.4, 6.4);

  // ışıklar
  scene.add(new THREE.AmbientLight(0xffffff, 0.35));
  const key = new THREE.DirectionalLight(0x9c8bff, 2.2);
  key.position.set(3, 4, 5);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xe7c168, 1.6);
  rim.position.set(-4, -2, -3);
  scene.add(rim);

  const group = new THREE.Group();
  scene.add(group);

  // çekirdek küre (tel kafes)
  const sphereGeo = new THREE.IcosahedronGeometry(1.55, 3);
  const sphere = new THREE.Mesh(
    sphereGeo,
    new THREE.MeshBasicMaterial({
      color: 0x8b7bff,
      wireframe: true,
      transparent: true,
      opacity: 0.34,
    })
  );
  group.add(sphere);

  // iç dolgu (cam görünüm)
  const inner = new THREE.Mesh(
    new THREE.SphereGeometry(1.42, 48, 48),
    new THREE.MeshStandardMaterial({
      color: 0x2a2350,
      roughness: 0.35,
      metalness: 0.75,
      transparent: true,
      opacity: 0.55,
      emissive: 0x2b2170,
      emissiveIntensity: 0.55,
    })
  );
  group.add(inner);

  // nokta bulutu (kabuk)
  const dotCount = 900;
  const positions = new Float32Array(dotCount * 3);
  for (let i = 0; i < dotCount; i++) {
    const u = Math.random();
    const v = Math.random();
    const theta = 2 * Math.PI * u;
    const phi = Math.acos(2 * v - 1);
    const r = 1.9 + Math.random() * 0.5;
    positions[i * 3] = r * Math.sin(phi) * Math.cos(theta);
    positions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
    positions[i * 3 + 2] = r * Math.cos(phi);
  }
  const dotGeo = new THREE.BufferGeometry();
  dotGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const dots = new THREE.Points(
    dotGeo,
    new THREE.PointsMaterial({ color: 0xe7c168, size: 0.028, transparent: true, opacity: 0.85 })
  );
  group.add(dots);

  // yörünge halkaları
  const rings = [];
  const ringSpecs = [
    { r: 2.5, color: 0x7c6cff, opacity: 0.55, tilt: 0.55 },
    { r: 2.95, color: 0xe7c168, opacity: 0.35, tilt: -0.85 },
    { r: 3.4, color: 0x9c8bff, opacity: 0.22, tilt: 1.15 },
  ];
  for (const spec of ringSpecs) {
    const curve = new THREE.EllipseCurve(0, 0, spec.r, spec.r, 0, Math.PI * 2);
    const pts = curve.getPoints(140).map((p) => new THREE.Vector3(p.x, p.y, 0));
    const geo = new THREE.BufferGeometry().setFromPoints(pts);
    const ring = new THREE.Line(
      geo,
      new THREE.LineBasicMaterial({ color: spec.color, transparent: true, opacity: spec.opacity })
    );
    ring.rotation.x = spec.tilt;
    ring.rotation.z = spec.tilt * 0.4;
    group.add(ring);
    rings.push(ring);
  }

  // halkaların üzerinde dönen uydular
  const satellites = ringSpecs.map((spec, i) => {
    const sat = new THREE.Mesh(
      new THREE.SphereGeometry(0.055, 16, 16),
      new THREE.MeshBasicMaterial({ color: i === 1 ? 0xe7c168 : 0xb8a9ff })
    );
    scene.add(sat);
    return { mesh: sat, r: spec.r, speed: 0.35 + i * 0.18, phase: i * 2.1, tilt: spec.tilt };
  });

  // fare ile sürükleme
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let velX = 0;
  let velY = 0;
  let rotX = 0;
  let rotY = 0;

  canvas.addEventListener("pointerdown", (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.setPointerCapture?.(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    velX = (e.clientX - lastX) * 0.0055;
    velY = (e.clientY - lastY) * 0.0055;
    lastX = e.clientX;
    lastY = e.clientY;
  });
  const stop = () => (dragging = false);
  canvas.addEventListener("pointerup", stop);
  canvas.addEventListener("pointerleave", stop);

  const resize = () => {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };
  resize();
  new ResizeObserver(resize).observe(stage);

  const clock = new THREE.Clock();
  const render = () => {
    const t = clock.getElapsedTime();

    if (!dragging) {
      velX *= 0.94;
      velY *= 0.94;
    }
    rotY += velX + (dragging ? 0 : 0.0016);
    rotX += velY;
    rotX = Math.max(-0.9, Math.min(0.9, rotX));
    group.rotation.y = rotY;
    group.rotation.x = rotX;

    sphere.rotation.y = t * 0.05;
    dots.rotation.y = -t * 0.09;
    rings.forEach((ring, i) => {
      ring.rotation.z += 0.0012 * (i % 2 === 0 ? 1 : -1);
    });

    for (const s of satellites) {
      const a = t * s.speed + s.phase;
      const x = Math.cos(a) * s.r;
      const y = Math.sin(a) * s.r;
      s.mesh.position.set(x, y * Math.cos(s.tilt), y * Math.sin(s.tilt) * 0.9);
      s.mesh.position.applyEuler(new THREE.Euler(rotX, rotY, 0));
    }

    renderer.render(scene, camera);
    requestAnimationFrame(render);
  };
  requestAnimationFrame(render);
})();
