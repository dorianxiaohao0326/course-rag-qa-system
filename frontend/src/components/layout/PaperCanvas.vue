<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as THREE from 'three'

/**
 * Three.js 纸面：纤维噪声、帘纹、边缘泛黄与鼠标光，
 * 让整站像一张摊开的棉纸。低分辨率渲染、隐藏时暂停。
 */
const host = ref(null)
let renderer, scene, camera, material, frame, onMove, onResize
const mouse = { x: 0.7, y: 0.75, tx: 0.7, ty: 0.75 }

const FRAGMENT = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform float uTime;
uniform vec2 uMouse;
uniform vec2 uRes;

float hash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash(i), hash(i + vec2(1, 0)), f.x),
    mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.55;
  for (int i = 0; i < 5; i++) {
    v += a * noise(p);
    p = p * 2.03 + vec2(17.3, 9.1);
    a *= 0.52;
  }
  return v;
}

void main() {
  vec2 uv = vUv;
  vec2 p = uv * vec2(uRes.x / uRes.y, 1.0);

  // 纸浆云团 + 长纤维（横向拉伸噪声）+ 细齿
  float formation = fbm(p * 3.2);
  float fibre = fbm(vec2(p.x * 60.0, p.y * 260.0));
  float fibre2 = fbm(vec2(p.x * 240.0, p.y * 50.0));
  float tooth = noise(p * 520.0);
  // 帘纹 laid lines（带抖动）+ 竖向链纹 chain lines
  float laid = sin(uv.y * uRes.y * 0.5 + noise(p * 8.0) * 1.6) * 0.5 + 0.5;
  float chain = sin(uv.x * uRes.x * 0.045 + noise(p * 5.0)) * 0.5 + 0.5;

  vec3 paper = vec3(0.957, 0.949, 0.910);
  vec3 shade = vec3(0.918, 0.902, 0.835);
  vec3 col = mix(shade, paper, formation);
  col += (fibre - 0.5) * 0.045;
  col += (fibre2 - 0.5) * 0.03;
  col += (tooth - 0.5) * 0.016;
  col -= laid * 0.007 + chain * 0.005;

  // 纸边泛黄（沿四边、边界不规则）+ 狐斑
  float dEdge = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
  float edge = smoothstep(0.16, 0.0, dEdge + (formation - 0.5) * 0.05);
  col = mix(col, vec3(0.895, 0.835, 0.695), edge * 0.42);
  float fox = smoothstep(0.94, 0.995, noise(p * 34.0));
  col = mix(col, vec3(0.72, 0.55, 0.36), fox * 0.16);
  // 一条对角折痕：高光线与暗线成对
  float creaseDist = abs((uv.x + uv.y * 0.62) - 1.28);
  col += exp(-creaseDist * creaseDist * 9000.0) * 0.05;
  col -= exp(-pow(creaseDist - 0.006, 2.0) * 9000.0) * 0.045;

  // 鼠标光：像台灯扫过纸面，纤维在光下浮现
  float d = distance(uv * vec2(uRes.x / uRes.y, 1.0),
                     uMouse * vec2(uRes.x / uRes.y, 1.0));
  float light = exp(-d * d * 3.2);
  // 背光透纸：暖黄、薄处更亮；纤维浮雕在光下显形
  col += light * vec3(1.0, 0.90, 0.68) * (0.045 + (0.55 - formation) * 0.07);
  float relief = dFdx(formation + fibre * 0.7) + dFdy(formation + fibre * 0.7);
  col += light * relief * 1.6;
  col += light * (fibre - 0.5) * 0.07;

  gl_FragColor = vec4(col, 1.0);
}
`

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  try {
    renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'low-power' })
  } catch {
    return
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 0.9))
  renderer.setSize(window.innerWidth, window.innerHeight)
  host.value.appendChild(renderer.domElement)

  scene = new THREE.Scene()
  camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)
  material = new THREE.ShaderMaterial({
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: FRAGMENT,
    uniforms: {
      uTime: { value: 0 },
      uMouse: { value: new THREE.Vector2(mouse.x, mouse.y) },
      uRes: { value: new THREE.Vector2(window.innerWidth, window.innerHeight) },
    },
  })
  scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material))

  onMove = (event) => {
    mouse.tx = event.clientX / window.innerWidth
    mouse.ty = 1 - event.clientY / window.innerHeight
  }
  onResize = () => {
    renderer.setSize(window.innerWidth, window.innerHeight)
    material.uniforms.uRes.value.set(window.innerWidth, window.innerHeight)
  }
  window.addEventListener('pointermove', onMove, { passive: true })
  window.addEventListener('resize', onResize)

  const clock = new THREE.Clock()
  const tick = () => {
    frame = requestAnimationFrame(tick)
    if (document.hidden) return
    mouse.x += (mouse.tx - mouse.x) * 0.045
    mouse.y += (mouse.ty - mouse.y) * 0.045
    material.uniforms.uMouse.value.set(mouse.x, mouse.y)
    material.uniforms.uTime.value = clock.getElapsedTime()
    renderer.render(scene, camera)
  }
  tick()
})

onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  window.removeEventListener('pointermove', onMove)
  window.removeEventListener('resize', onResize)
  renderer?.dispose()
})
</script>

<template>
  <div ref="host" class="paper-canvas" aria-hidden="true"></div>
</template>

<style scoped>
.paper-canvas {
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
}
.paper-canvas :deep(canvas) {
  display: block;
}
</style>
