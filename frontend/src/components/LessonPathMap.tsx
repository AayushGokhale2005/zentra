import { useLayoutEffect, useRef, useState } from 'react'
import { BookOpen, Check, Lock, Star } from 'lucide-react'
import type { LearningNode } from '../types'

type Pt = { x: number; y: number }

/** Duolingo-style vertical winding learning path. */
export function LessonPathMap({
  nodes,
  selectedId,
  onSelect,
}: {
  nodes: LearningNode[]
  selectedId: string | null
  onSelect: (id: string) => void
}) {
  const rootRef = useRef<HTMLDivElement>(null)
  const nodeRefs = useRef<(HTMLButtonElement | null)[]>([])
  const [size, setSize] = useState({ w: 0, h: 0 })
  const [points, setPoints] = useState<Pt[]>([])

  useLayoutEffect(() => {
    const root = rootRef.current
    if (!root) return

    function measure() {
      if (!root) return
      const rootBox = root.getBoundingClientRect()
      const next: Pt[] = []
      for (let i = 0; i < nodes.length; i++) {
        const el = nodeRefs.current[i]
        if (!el) continue
        const box = el.getBoundingClientRect()
        next.push({
          x: box.left - rootBox.left + box.width / 2,
          y: box.top - rootBox.top + box.height / 2 - 4,
        })
      }
      setSize({ w: root.clientWidth, h: root.clientHeight })
      setPoints(next)
    }

    measure()
    const ro = new ResizeObserver(measure)
    ro.observe(root)
    window.addEventListener('resize', measure)
    return () => {
      ro.disconnect()
      window.removeEventListener('resize', measure)
    }
  }, [nodes])

  if (nodes.length === 0) return null

  const pathD = buildSmoothPath(points)

  return (
    <div className="duo-path" ref={rootRef}>
      {size.w > 0 && pathD ? (
        <svg className="duo-path-curve" width={size.w} height={size.h} aria-hidden="true">
          <path
            d={pathD}
            className="duo-path-stroke duo-path-stroke-under"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d={pathD}
            className="duo-path-stroke duo-path-stroke-over"
            fill="none"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      ) : null}
      <ol className="duo-path-list">
        {nodes.map((node, index) => {
          const side = index % 2 === 0 ? 'left' : 'right'
          const selected = node.id === selectedId
          const done = node.status === 'mastered'
          const current = node.status === 'active'
          const locked = !done && !current

          return (
            <li key={node.id} className={`duo-path-row duo-path-row-${side}`}>
              <button
                type="button"
                ref={(el) => {
                  nodeRefs.current[index] = el
                }}
                className={[
                  'duo-node',
                  done ? 'is-done' : '',
                  current ? 'is-current' : '',
                  locked ? 'is-locked' : '',
                  selected ? 'is-selected' : '',
                ]
                  .filter(Boolean)
                  .join(' ')}
                onClick={() => onSelect(node.id)}
                aria-current={selected ? 'step' : undefined}
                aria-label={`${node.topic} (${done ? 'done' : current ? 'current' : 'locked'})`}
              >
                {current ? <span className="duo-start-badge">START</span> : null}
                <span className="duo-node-orb">
                  {done ? <Check size={28} strokeWidth={3} /> : null}
                  {current ? <Star size={26} strokeWidth={2.4} fill="currentColor" /> : null}
                  {locked ? <Lock size={22} strokeWidth={2.4} /> : null}
                  {!done && !current && !locked ? <BookOpen size={24} strokeWidth={2.2} /> : null}
                </span>
                <span className="duo-node-shadow" aria-hidden="true" />
              </button>
              <div className={`duo-node-copy ${selected ? 'is-selected' : ''}`}>
                <small>{done ? 'Completed' : current ? 'Up next' : `Lesson ${index + 1}`}</small>
                <b>{node.topic}</b>
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}

function buildSmoothPath(points: Pt[]) {
  if (points.length < 2) return ''
  let d = `M ${points[0].x.toFixed(1)} ${points[0].y.toFixed(1)}`
  for (let i = 1; i < points.length; i++) {
    const prev = points[i - 1]
    const curr = points[i]
    const midY = (prev.y + curr.y) / 2
    d += ` C ${prev.x.toFixed(1)} ${midY.toFixed(1)}, ${curr.x.toFixed(1)} ${midY.toFixed(1)}, ${curr.x.toFixed(1)} ${curr.y.toFixed(1)}`
  }
  return d
}
