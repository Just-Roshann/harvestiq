"use client";

import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";

const TERRAIN_VERTEX = `
  uniform float uTime;
  uniform float uScroll;
  uniform vec2 uPointer;
  varying float vElevation;
  varying vec2 vUv;
  varying float vFogDepth;

  void main() {
    vUv = uv;
    vec3 pos = position;

    // Sweeping terraced agricultural field ridges inspired by HARVESTIQ H monogram
    float wave1 = sin(pos.x * 0.24 + uTime * 0.35 + uPointer.x * 0.8) * 0.85;
    float wave2 = cos(pos.y * 0.30 - uTime * 0.25 + uPointer.y * 0.6) * 0.62;
    float ridge = sin((pos.x * 0.14 + pos.y * 0.22) + uTime * 0.22) * 1.15;
    // Slight terrace quantisation softened smoothly for topographic crop contours
    float combined = wave1 + wave2 + ridge;
    float terrace = combined + sin(combined * 3.8) * 0.08;

    // Scroll morphs calm rolling fields toward sharper market-curve peaks
    pos.z += mix(terrace, combined * 1.25 + sin(pos.x * 0.65) * 0.45, smoothstep(0.0, 0.9, uScroll));

    vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
    vElevation = pos.z;
    vFogDepth = -mvPosition.z;
    gl_Position = projectionMatrix * mvPosition;
  }
`;

const TERRAIN_FRAGMENT = `
  uniform float uTime;
  uniform float uScroll;
  varying float vElevation;
  varying vec2 vUv;
  varying float vFogDepth;

  void main() {
    // Deep forest -> sage -> olive-gold topographic contour lines
    vec3 deepForest = vec3(0.055, 0.102, 0.086);   // #0E1A16
    vec3 forest     = vec3(0.082, 0.157, 0.130);   // #152821
    vec3 sage       = vec3(0.412, 0.525, 0.425);   // #69866C
    vec3 gold       = vec3(0.824, 0.718, 0.486);   // #D2B77C
    vec3 olive      = vec3(0.384, 0.522, 0.196);   // #628532

    float h = smoothstep(-2.0, 2.3, vElevation);
    vec3 col = mix(deepForest, forest, smoothstep(0.0, 0.55, h));
    col = mix(col, olive * 0.65, smoothstep(0.48, 0.85, h) * 0.55);

    // Crisp luminous topographic field lines
    float contour = abs(fract(vElevation * 2.15) - 0.5);
    float line = 1.0 - smoothstep(0.0, 0.048, contour);
    vec3 lineCol = mix(sage * 0.85, gold, smoothstep(0.45, 0.95, h) + uScroll * 0.35);
    col += line * lineCol * (0.28 + 0.35 * h);

    // Subtle moving golden scanlight wave across ridges (agricultural -> data transition)
    float sweep = smoothstep(0.92, 1.0, sin(vUv.x * 14.0 - uTime * 0.9 + vUv.y * 4.0));
    col += sweep * gold * 0.14;

    // Distance atmospheric fade into dark forest background
    float fog = smoothstep(10.0, 32.0, vFogDepth);
    vec3 fogColor = vec3(0.048, 0.088, 0.072);
    col = mix(col, fogColor, fog);

    gl_FragColor = vec4(col, 1.0);
  }
`;

/**
 * Signature HARVESTIQ WebGL 3D Living Landscape (Three.js + custom GLSL shaders).
 * - Terraced undulating agricultural terrain morphing subtly with scroll depth.
 * - Golden-hour rising sun sphere with soft additive Fresnel atmosphere halo.
 * - Luminous gold & sage market-curve ribbons flowing above the horizon.
 * - Instanced drifting golden grain/pollen particles.
 * - Full GPU disposal, reduced-motion static render, and graceful fallback.
 */
export function WebGLLivingLandscape({ className = "" }: { className?: string }) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [fallback, setFallback] = useState(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: "high-performance",
      });
    } catch {
      setFallback(true);
      return;
    }

    const width = Math.max(1, container.clientWidth);
    const height = Math.max(1, container.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    renderer.setClearColor(0x0c1612, 1);
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x0c1612, 0.032);

    const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
    camera.position.set(0, 3.8, 12.2);
    camera.lookAt(0, 0.3, -2.0);

    // 1. Custom GLSL Terraced Terrain Mesh
    const terrainGeo = new THREE.PlaneGeometry(44, 30, 128, 96);
    const uniforms = {
      uTime: { value: 0 },
      uScroll: { value: 0 },
      uPointer: { value: new THREE.Vector2(0, 0) },
    };
    const terrainMat = new THREE.ShaderMaterial({
      vertexShader: TERRAIN_VERTEX,
      fragmentShader: TERRAIN_FRAGMENT,
      uniforms,
      side: THREE.FrontSide,
    });
    const terrain = new THREE.Mesh(terrainGeo, terrainMat);
    terrain.rotation.x = -Math.PI * 0.44;
    terrain.position.set(0, -1.65, -4.2);
    scene.add(terrain);

    // 2. Golden Sunrise Disc & Atmospheric Halo (echoing the H monogram rising sun)
    const sunGeo = new THREE.SphereGeometry(2.3, 40, 40);
    const sunMat = new THREE.MeshBasicMaterial({
      color: 0xdfb159,
      transparent: true,
      opacity: 0.72,
    });
    const sun = new THREE.Mesh(sunGeo, sunMat);
    sun.position.set(1.2, 1.35, -13.5);
    scene.add(sun);

    const haloGeo = new THREE.PlaneGeometry(18, 18);
    const haloCanvas = document.createElement("canvas");
    haloCanvas.width = 256;
    haloCanvas.height = 256;
    const hctx = haloCanvas.getContext("2d")!;
    const grad = hctx.createRadialGradient(128, 128, 6, 128, 128, 124);
    grad.addColorStop(0, "rgba(232, 192, 108, 0.52)");
    grad.addColorStop(0.32, "rgba(210, 183, 124, 0.22)");
    grad.addColorStop(0.68, "rgba(124, 151, 128, 0.06)");
    grad.addColorStop(1, "rgba(12, 22, 18, 0)");
    hctx.fillStyle = grad;
    hctx.fillRect(0, 0, 256, 256);
    const haloTex = new THREE.CanvasTexture(haloCanvas);
    const haloMat = new THREE.MeshBasicMaterial({
      map: haloTex,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const halo = new THREE.Mesh(haloGeo, haloMat);
    halo.position.set(1.2, 1.35, -14.2);
    scene.add(halo);

    // 3. Flowing Market-Intelligence Data Ribbons over the hills
    const ribbonGeos: THREE.BufferGeometry[] = [];
    const ribbonMats: THREE.LineBasicMaterial[] = [];
    const ribbons: THREE.Line[] = [];
    for (let r = 0; r < 3; r++) {
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i <= 64; i++) {
        const t = i / 64;
        const x = (t - 0.5) * 28;
        const y = 0.25 + r * 0.48 + Math.sin(t * Math.PI * 3 + r) * 0.55 + t * 1.4;
        const z = -2.2 - r * 2.2;
        pts.push(new THREE.Vector3(x, y, z));
      }
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      const mat = new THREE.LineBasicMaterial({
        color: r === 1 ? 0xd2b77c : 0x7c9780,
        transparent: true,
        opacity: r === 1 ? 0.55 : 0.28,
      });
      const line = new THREE.Line(geo, mat);
      scene.add(line);
      ribbonGeos.push(geo);
      ribbonMats.push(mat);
      ribbons.push(line);
    }

    // 4. Floating Golden Grain / Pollen Micro-Particles
    const pCount = 240;
    const pPositions = new Float32Array(pCount * 3);
    const pSeeds = new Float32Array(pCount);
    for (let i = 0; i < pCount; i++) {
      pPositions[i * 3] = (Math.random() - 0.5) * 28;
      pPositions[i * 3 + 1] = Math.random() * 8 - 1.2;
      pPositions[i * 3 + 2] = -Math.random() * 18 + 2;
      pSeeds[i] = Math.random() * Math.PI * 2;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(pPositions, 3));
    const pMat = new THREE.PointsMaterial({
      color: 0xe4cf9e,
      size: 0.085,
      transparent: true,
      opacity: 0.65,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const particles = new THREE.Points(pGeo, pMat);
    scene.add(particles);

    // Pointer & scroll listeners
    let targetPX = 0;
    let targetPY = 0;
    const onPointerMove = (e: PointerEvent) => {
      targetPX = (e.clientX / Math.max(window.innerWidth, 1) - 0.5) * 2;
      targetPY = (e.clientY / Math.max(window.innerHeight, 1) - 0.5) * 2;
    };
    window.addEventListener("pointermove", onPointerMove, { passive: true });

    const onResize = () => {
      if (!container) return;
      const w = Math.max(1, container.clientWidth);
      const h = Math.max(1, container.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", onResize);

    const clock = new THREE.Clock();
    let rafId = 0;

    const renderFrame = () => {
      const elapsed = reducedMotion ? 0 : clock.getElapsedTime();
      uniforms.uTime.value = elapsed;
      const scrollRatio = Math.min(1, window.scrollY / Math.max(window.innerHeight * 1.15, 1));
      uniforms.uScroll.value += (scrollRatio - uniforms.uScroll.value) * 0.08;

      uniforms.uPointer.value.x += (targetPX - uniforms.uPointer.value.x) * 0.04;
      uniforms.uPointer.value.y += (targetPY - uniforms.uPointer.value.y) * 0.04;

      // Calm pointer camera drift + scroll dive toward horizon
      camera.position.x = uniforms.uPointer.value.x * 0.95;
      camera.position.y = 3.8 - uniforms.uPointer.value.y * 0.35 - uniforms.uScroll.value * 1.4;
      camera.position.z = 12.2 - uniforms.uScroll.value * 3.8;
      camera.lookAt(0, 0.35 - uniforms.uScroll.value * 0.5, -3.5);

      // Gentle sunrise drift with scroll
      sun.position.y = 1.35 + uniforms.uScroll.value * 0.95;
      halo.position.y = sun.position.y;

      // Subtle breathing on ribbons
      ribbons.forEach((line, idx) => {
        line.position.y = Math.sin(elapsed * 0.55 + idx * 1.4) * 0.12 + uniforms.uScroll.value * 0.6;
      });

      // Gentle upward float on particles
      if (!reducedMotion) {
        const arr = pGeo.attributes.position.array as Float32Array;
        for (let i = 0; i < pCount; i++) {
          arr[i * 3 + 1] += 0.004 + (i % 3) * 0.0018;
          arr[i * 3] += Math.sin(elapsed * 0.4 + pSeeds[i]) * 0.0025;
          if (arr[i * 3 + 1] > 6.8) arr[i * 3 + 1] = -1.2;
        }
        pGeo.attributes.position.needsUpdate = true;
      }

      renderer.render(scene, camera);
      if (!reducedMotion) {
        rafId = requestAnimationFrame(renderFrame);
      }
    };

    renderFrame();

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("resize", onResize);
      terrainGeo.dispose();
      terrainMat.dispose();
      sunGeo.dispose();
      sunMat.dispose();
      haloGeo.dispose();
      haloMat.dispose();
      haloTex.dispose();
      ribbonGeos.forEach((g) => g.dispose());
      ribbonMats.forEach((m) => m.dispose());
      pGeo.dispose();
      pMat.dispose();
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  if (fallback) {
    return (
      <div
        className={`w-full h-full bg-gradient-to-b from-forest-deep via-forest to-[#0c1612] relative overflow-hidden ${className}`}
        aria-hidden="true"
      >
        <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[520px] h-[520px] rounded-full bg-gold/20 blur-[110px]" />
      </div>
    );
  }

  return <div ref={containerRef} className={`w-full h-full ${className}`} aria-hidden="true" />;
}
