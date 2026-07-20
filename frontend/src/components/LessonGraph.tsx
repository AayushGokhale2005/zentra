import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js'
import type { LearningNode } from '../types'

type GraphNode = {
  id: string
  topic: string
  status: string
  position: number
  x: number
  y: number
  z: number
}

function layoutNodes(nodes: LearningNode[]): GraphNode[] {
  const n = Math.max(nodes.length, 1)
  const radius = Math.max(3.2, n * 0.55)
  return nodes.map((node, index) => {
    const angle = (index / n) * Math.PI * 2 - Math.PI / 2
    const ring = 0.15 * Math.sin(index * 1.7)
    return {
      id: node.id,
      topic: node.topic,
      status: node.status,
      position: node.position,
      x: Math.cos(angle) * radius,
      y: ring * 2.2,
      z: Math.sin(angle) * radius,
    }
  })
}

function statusColor(status: string): THREE.Color {
  if (status === 'mastered') return new THREE.Color('#2f7d4a')
  if (status === 'active') return new THREE.Color('#17181c')
  return new THREE.Color('#9aa0ab')
}

export function LessonGraph({
  nodes,
  selectedId,
  onSelect,
}: {
  nodes: LearningNode[]
  selectedId: string | null
  onSelect: (id: string) => void
}) {
  const mountRef = useRef<HTMLDivElement | null>(null)
  const selectedRef = useRef(selectedId)
  const onSelectRef = useRef(onSelect)
  const graph = useMemo(() => layoutNodes(nodes), [nodes])

  useEffect(() => {
    selectedRef.current = selectedId
  }, [selectedId])

  useEffect(() => {
    onSelectRef.current = onSelect
  }, [onSelect])

  useEffect(() => {
    const mount = mountRef.current
    if (!mount) return

    const width = mount.clientWidth
    const height = mount.clientHeight

    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#eef0f4')
    scene.fog = new THREE.Fog('#eef0f4', 18, 42)

    const camera = new THREE.PerspectiveCamera(48, width / height, 0.1, 100)
    camera.position.set(0, 4.2, 9)

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.setSize(width, height)
    mount.appendChild(renderer.domElement)

    const labelRenderer = new CSS2DRenderer()
    labelRenderer.setSize(width, height)
    labelRenderer.domElement.style.position = 'absolute'
    labelRenderer.domElement.style.inset = '0'
    labelRenderer.domElement.style.pointerEvents = 'none'
    mount.appendChild(labelRenderer.domElement)

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.06
    controls.minDistance = 5
    controls.maxDistance = 24
    controls.maxPolarAngle = Math.PI * 0.49
    controls.target.set(0, 0, 0)

    scene.add(new THREE.AmbientLight(0xffffff, 0.85))
    const key = new THREE.DirectionalLight(0xffffff, 0.85)
    key.position.set(6, 10, 4)
    scene.add(key)

    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(16, 64),
      new THREE.MeshBasicMaterial({ color: 0xe6e8ee, transparent: true, opacity: 0.55 }),
    )
    floor.rotation.x = -Math.PI / 2
    floor.position.y = -1.6
    scene.add(floor)

    const nodeMeshes: THREE.Mesh[] = []
    const meshById = new Map<string, THREE.Mesh>()
    const group = new THREE.Group()
    scene.add(group)

    // Edges along plan order
    if (graph.length > 1) {
      const points: THREE.Vector3[] = []
      for (let i = 0; i < graph.length - 1; i += 1) {
        const a = graph[i]
        const b = graph[i + 1]
        points.push(new THREE.Vector3(a.x, a.y, a.z), new THREE.Vector3(b.x, b.y, b.z))
      }
      const edgeGeom = new THREE.BufferGeometry().setFromPoints(points)
      const edges = new THREE.LineSegments(
        edgeGeom,
        new THREE.LineBasicMaterial({ color: 0xb8bcc6, transparent: true, opacity: 0.7 }),
      )
      group.add(edges)
    }

    // Soft hub in the center
    const hub = new THREE.Mesh(
      new THREE.SphereGeometry(0.35, 32, 32),
      new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35, metalness: 0.05 }),
    )
    group.add(hub)
    const hubRing = new THREE.Mesh(
      new THREE.TorusGeometry(0.7, 0.03, 12, 48),
      new THREE.MeshBasicMaterial({ color: 0xd0d4dc }),
    )
    hubRing.rotation.x = Math.PI / 2
    group.add(hubRing)

    for (const node of graph) {
      const mesh = new THREE.Mesh(
        new THREE.SphereGeometry(node.status === 'active' ? 0.48 : 0.38, 36, 36),
        new THREE.MeshStandardMaterial({
          color: statusColor(node.status),
          roughness: 0.4,
          metalness: 0.08,
          emissive: node.status === 'active' ? new THREE.Color('#222428') : new THREE.Color('#000000'),
          emissiveIntensity: node.status === 'active' ? 0.18 : 0,
        }),
      )
      mesh.position.set(node.x, node.y, node.z)
      mesh.userData = { id: node.id, status: node.status }
      group.add(mesh)
      nodeMeshes.push(mesh)
      meshById.set(node.id, mesh)

      // Spoke to hub
      const spoke = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints([
          new THREE.Vector3(0, 0, 0),
          new THREE.Vector3(node.x, node.y, node.z),
        ]),
        new THREE.LineBasicMaterial({ color: 0xc9ced8, transparent: true, opacity: 0.45 }),
      )
      group.add(spoke)

      const label = document.createElement('div')
      label.className = 'graph-label'
      label.textContent = node.topic
      const labelObj = new CSS2DObject(label)
      labelObj.position.set(0, 0.72, 0)
      mesh.add(labelObj)
    }

    const raycaster = new THREE.Raycaster()
    const pointer = new THREE.Vector2()
    let frame = 0
    let disposed = false

    function applySelection() {
      for (const mesh of nodeMeshes) {
        const material = mesh.material as THREE.MeshStandardMaterial
        const isSelected = mesh.userData.id === selectedRef.current
        const base = statusColor(String(mesh.userData.status))
        material.color.copy(base)
        material.emissiveIntensity = isSelected ? 0.35 : mesh.userData.status === 'active' ? 0.18 : 0
        mesh.scale.setScalar(isSelected ? 1.28 : 1)
      }
    }

    function onPointerDown(event: PointerEvent) {
      const rect = renderer.domElement.getBoundingClientRect()
      pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
      pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
      raycaster.setFromCamera(pointer, camera)
      const hits = raycaster.intersectObjects(nodeMeshes, false)
      if (hits[0]) {
        const id = String(hits[0].object.userData.id)
        onSelectRef.current(id)
      }
    }

    function onResize() {
      if (!mount) return
      const w = mount.clientWidth
      const h = mount.clientHeight
      camera.aspect = w / h
      camera.updateProjectionMatrix()
      renderer.setSize(w, h)
      labelRenderer.setSize(w, h)
    }

    function animate() {
      if (disposed) return
      frame = requestAnimationFrame(animate)
      group.rotation.y += 0.0018
      applySelection()
      controls.update()
      renderer.render(scene, camera)
      labelRenderer.render(scene, camera)
    }

    renderer.domElement.addEventListener('pointerdown', onPointerDown)
    window.addEventListener('resize', onResize)
    animate()

    return () => {
      disposed = true
      cancelAnimationFrame(frame)
      window.removeEventListener('resize', onResize)
      renderer.domElement.removeEventListener('pointerdown', onPointerDown)
      controls.dispose()
      renderer.dispose()
      if (renderer.domElement.parentElement === mount) mount.removeChild(renderer.domElement)
      if (labelRenderer.domElement.parentElement === mount) mount.removeChild(labelRenderer.domElement)
      scene.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.geometry.dispose()
          const mat = obj.material
          if (Array.isArray(mat)) mat.forEach((m) => m.dispose())
          else mat.dispose()
        }
      })
    }
  }, [graph])

  return <div className="lesson-graph" ref={mountRef} />
}
