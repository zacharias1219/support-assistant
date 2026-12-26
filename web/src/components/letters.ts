import { gsap } from 'gsap'
import {
  CanvasTexture,
  Color,
  ColorManagement,
  DoubleSide,
  LinearSRGBColorSpace,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShaderMaterial,
  WebGLRenderer,
} from 'three'
import { LETTERS } from '@/lib'

/** What the login page tells the scene. */
export type Letters = {
  typed: (count: number) => void // one letter gets its marker line for each character
  wrong: () => void
  leave: () => Promise<void> // the flight into the desk
  stop: () => void
}

const FAR = 15 // the camera's distance to the greeting
const HALF = Math.tan(MathUtils.degToRad(16))
const COUNT = 30
const PAGE = { width: 512, height: 690, margin: 46 }

// Bends the paper and lights it.
const VERTEX = `
  uniform float time, seed;
  varying vec2 at;
  varying vec3 normalOut;
  varying float depth;
  void main() {
    at = uv;
    vec3 p = position;
    float a = uv.x * 2.4 + seed + time * .8, b = uv.y * 2.1 + seed * 1.7 - time * .6;
    p.z += .22 * sin(a) + .16 * sin(b);
    normalOut = normalize(normalMatrix * vec3(-.24 * cos(a), -.112 * cos(b), 1.));
    vec4 view = modelViewMatrix * vec4(p, 1.);
    depth = -view.z;
    gl_Position = projectionMatrix * view;
  }`

// Draws the letter, sweeps the marker over its proof, and lets far letters sink into the background.
const FRAGMENT = `
  uniform sampler2D ink, proof;
  uniform float sweep, bad, light;
  uniform vec3 back, marker, wrong;
  varying vec2 at;
  varying vec3 normalOut;
  varying float depth;
  void main() {
    vec3 n = gl_FrontFacing ? normalOut : -normalOut;
    float lit = min(1., .82 + .26 * max(dot(n, normalize(vec3(-.5, .7, .6))), 0.));
    vec3 page = gl_FrontFacing ? texture2D(ink, at).rgb : vec3(.93, .94, .97);
    float marked = gl_FrontFacing ? texture2D(proof, at).r * step(at.x, sweep) : 0.;
    page = mix(page, page * mix(marker, wrong, bad), marked) * lit * light;
    float sunk = .5 * smoothstep(14., 16.5, depth) + .42 * smoothstep(16., 28., depth); // white words stay readable
    gl_FragColor = vec4(mix(page, back, sunk), 1.);
  }`

function wrap(c: CanvasRenderingContext2D, text: string) {
  const lines = ['']
  for (const word of text.split(' ')) {
    const longer = `${lines.at(-1)} ${word}`.trim()
    if (c.measureText(longer).width > PAGE.width - 2 * PAGE.margin) lines.push(word)
    else lines[lines.length - 1] = longer
  }
  return lines
}

function blank(width: number, height: number, color?: string) {
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(width))
  canvas.height = Math.max(1, Math.round(height))
  const c = canvas.getContext('2d')!
  if (color) {
    c.fillStyle = color
    c.fillRect(0, 0, width, height)
  }
  return c
}

/** One letter as two pictures: what is written, and where its proof stands. */
function write({ question, proof, answer }: (typeof LETTERS)[number]) {
  const ink = blank(PAGE.width, PAGE.height, '#fff')
  const mask = blank(PAGE.width, PAGE.height, '#000')
  mask.fillStyle = '#fff'
  let y = 98
  const put = (text: string, font: string, step: number, color: string, marked = false) => {
    ink.font = `${font} "Geist Variable", sans-serif`
    ink.fillStyle = color
    for (const line of wrap(ink, text)) {
      if (marked) mask.fillRect(PAGE.margin - 8, y - step * 0.76, ink.measureText(line).width + 16, step * 1.02)
      ink.fillText(line, PAGE.margin, y)
      y += step
    }
    y += 34
  }
  put(question, '600 50px', 56, '#16181d')
  put(proof, '500 33px', 47, '#16181d', true)
  put(answer, '400 30px', 43, '#6d727d')
  return [ink, mask].map(({ canvas }) => new CanvasTexture(canvas))
}

/** Letters circle the greeting, in front of it and behind it. Throws when the browser has no WebGL. */
export function flyLetters(canvas: HTMLCanvasElement, greeting: HTMLElement, onLost: () => void): Letters {
  ColorManagement.enabled = false // the page's colours are used as written
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true })
  renderer.outputColorSpace = LinearSRGBColorSpace
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75))
  const scene = new Scene()
  const camera = new PerspectiveCamera(32, 1, 0.1, 60)

  const shared = {
    time: { value: 0 },
    bad: { value: 0 },
    light: { value: 1 },
    back: { value: new Color() },
    marker: { value: new Color('#ffe95c') },
    wrong: { value: new Color('#ff9c54') },
  }
  const pages = LETTERS.map(write)
  for (const texture of pages.flat()) texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy())
  const paper = new PlaneGeometry(2.2, 2.965, 14, 18)
  const letters = Array.from({ length: COUNT }, (_, i) => {
    const [ink, proof] = pages[(i * 3 + Math.floor(i / 5) * 2) % pages.length] // neighbours in the ring differ
    const material = new ShaderMaterial({
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      side: DoubleSide,
      uniforms: { ...shared, ink: { value: ink }, proof: { value: proof }, seed: { value: i * 1.37 }, sweep: { value: 0 } },
    })
    const mesh = new Mesh(paper, material)
    scene.add(mesh)
    return { mesh, sweep: material.uniforms.sweep }
  })

  // The greeting is drawn once more inside the scene, exactly over the real one, so that letters can pass before it.
  const wordsLook = new MeshBasicMaterial({ transparent: true, depthWrite: false })
  const words = new Mesh(new PlaneGeometry(1, 1), wordsLook)
  words.renderOrder = 1
  scene.add(words)

  const state = { out: 0, orbit: 0, away: 0, jolt: 0, x: 0, y: 0 }
  let narrow = false
  let wide = 1

  function measure() {
    const { clientWidth: w, clientHeight: h } = canvas
    if (!w || !h) return
    narrow = w < 720
    wide = w / h
    renderer.setSize(w, h, false)
    camera.aspect = wide
    camera.updateProjectionMatrix()

    const look = getComputedStyle(canvas)
    shared.back.value.set(look.getPropertyValue('--sky').trim())
    shared.light.value = Number(look.getPropertyValue('--paper-light'))

    const place = canvas.getBoundingClientRect()
    const box = greeting.getBoundingClientRect()
    const unit = (2 * FAR * HALF) / h
    const pad = box.height * 0.15 // room for what reaches below the last line
    const scale = renderer.getPixelRatio()
    const c = blank(box.width * scale, (box.height + 2 * pad) * scale)
    c.scale(scale, scale)
    const style = getComputedStyle(greeting)
    c.font = `${style.fontWeight} ${style.fontSize} "Geist Variable", sans-serif`
    c.letterSpacing = style.letterSpacing
    c.fillStyle = '#fff'
    for (const line of greeting.children) {
      const { top, height, left } = line.getBoundingClientRect()
      const { fontBoundingBoxAscent: up, fontBoundingBoxDescent: down } = c.measureText('x')
      c.fillText(line.textContent!, left - box.left, top - box.top + pad + (height - up - down) / 2 + up)
    }
    wordsLook.map?.dispose()
    wordsLook.map = new CanvasTexture(c.canvas)
    wordsLook.needsUpdate = true
    words.scale.set(box.width * unit, (box.height + 2 * pad) * unit, 1)
    words.position.set(
      (box.left - place.left + box.width / 2 - w / 2) * unit,
      (h / 2 - (box.top - place.top + box.height / 2)) * unit,
      0,
    )
  }

  function arrange() {
    const { out, orbit, away, jolt, x, y } = state
    letters.forEach(({ mesh }, i) => {
      // A tall ring around the greeting. Each letter climbs slowly and starts again below.
      const climb = (i * 0.7549 + orbit * 0.045) % 1
      const angle = i * 2.4 + orbit * 0.16
      const reach = 0.72 + 0.5 * ((i * 7) % 5) * 0.25
      const z = Math.sin(angle) * 6.5 * reach - 3.5
      const view = (FAR - z) * HALF // half of what the camera sees at this depth
      const near = MathUtils.smoothstep(z, -2, 2) // what passes in front keeps to the right of the greeting
      const side = narrow ? 0.2 + Math.cos(angle) * 0.9 + near * 0.45 : 0.2 + Math.cos(angle) * 0.85 * reach + near * 0.75
      const px = side * view * wide
      const py = (climb * 2.9 - 1.45) * view
      const burst = 1 + away * (2 + (i % 4) * 0.6)
      mesh.position.set(px * out * burst, py * out * burst + (1 - out) * -9, z * out + away * 5 - (1 - out) * i * 0.06)
      mesh.rotation.set(
        Math.sin(angle * 1.3 + i) * 0.4 * out + y * 0.14 + away * 0.8,
        -Math.cos(angle) * 0.6 * out + x * 0.22,
        Math.sin(i * 1.9 + orbit * 0.1) * 0.35 * out + jolt * (i % 2 ? 0.16 : -0.16),
      )
      mesh.scale.setScalar(narrow ? 0.62 : 1)
    })
    camera.position.set(x * 0.5 * (1 - away), -y * 0.3 * (1 - away), FAR - away * 13)
    camera.lookAt(0, 0, -20)
  }

  // GSAP's clock drives everything, and rests while the page is hidden.
  const speed = { value: 1 }
  const tick = (_: number, delta: number) => {
    const passed = Math.min(delta, 50) / 1000
    shared.time.value += passed
    state.orbit += passed * speed.value
    arrange()
    renderer.render(scene, camera)
  }
  const followX = gsap.quickTo(state, 'x', { duration: 0.9, ease: 'power3' })
  const followY = gsap.quickTo(state, 'y', { duration: 0.9, ease: 'power3' })
  const move = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse') return
    followX((e.clientX / innerWidth) * 2 - 1)
    followY((e.clientY / innerHeight) * 2 - 1)
  }
  const rest = () => {
    followX(0)
    followY(0)
  }
  const lost = (e: Event) => {
    e.preventDefault()
    stop()
    onLost()
  }
  const resized = new ResizeObserver(measure)
  const theme = matchMedia('(prefers-color-scheme: dark)')

  let stopped = false
  function stop() {
    if (stopped) return
    stopped = true
    gsap.ticker.remove(tick)
    gsap.killTweensOf([state, speed, shared.bad, ...letters.map(({ sweep }) => sweep)])
    resized.disconnect()
    theme.removeEventListener('change', measure)
    removeEventListener('pointermove', move)
    removeEventListener('blur', rest)
    canvas.removeEventListener('webglcontextlost', lost)
    for (const texture of pages.flat()) texture.dispose()
    for (const { mesh } of letters) mesh.material.dispose()
    wordsLook.map?.dispose()
    wordsLook.dispose()
    words.geometry.dispose()
    paper.dispose()
    renderer.dispose()
  }

  measure()
  resized.observe(canvas)
  resized.observe(greeting)
  theme.addEventListener('change', measure)
  addEventListener('pointermove', move, { passive: true })
  addEventListener('blur', rest)
  canvas.addEventListener('webglcontextlost', lost)
  gsap.ticker.add(tick)
  gsap.to(state, { out: 1, duration: 1.9, ease: 'expo.out' })
  gsap.from(speed, { value: 14, duration: 2.2, ease: 'power3.out' })

  const marked: typeof letters = []
  /** The letter whose front is easiest to read now. */
  function next() {
    const free = letters.filter((letter) => !marked.includes(letter))
    const worth = ({ mesh: { position: p } }: (typeof letters)[number]) => {
      const view = (FAR - p.z) * HALF
      const inside = Math.abs(p.x) < view * wide * 0.9 && Math.abs(p.y) < view * 0.9
      return (inside ? 100 : 0) + p.z
    }
    return free.sort((a, b) => worth(b) - worth(a))[0]
  }

  return {
    typed(count) {
      if (count === marked.length) return
      while (marked.length < Math.min(count, COUNT)) {
        const letter = next()
        marked.push(letter)
        gsap.to(letter.sweep, { value: 1, duration: 0.55, ease: 'power2.out', overwrite: true })
      }
      while (marked.length > count) gsap.to(marked.pop()!.sweep, { value: 0, duration: 0.3, overwrite: true })
      gsap.fromTo(speed, { value: 7 }, { value: 1, duration: 1.1, ease: 'power2.out', overwrite: true })
    },
    wrong() {
      gsap.fromTo(state, { jolt: 1 }, { jolt: 0, duration: 1.1, ease: 'elastic.out(1, .3)' })
      gsap.fromTo(shared.bad, { value: 1 }, { value: 0, duration: 0.8, delay: 0.9, overwrite: true })
    },
    leave: () =>
      new Promise((done) => {
        gsap.to(speed, { value: 10, duration: 0.9, overwrite: true })
        gsap.to(state, { away: 1, duration: 1.15, ease: 'power3.in', onComplete: done })
      }),
    stop,
  }
}
