import type { ReactNode } from 'react'

/** Shared page header — matches Lessons studio vibe across subsections. */
export function StudioHeader({
  kicker,
  title,
  meta,
  actions,
}: {
  kicker: ReactNode
  title: ReactNode
  meta?: ReactNode
  actions?: ReactNode
}) {
  return (
    <header className="studio-top">
      <div>
        <p className="studio-kicker">{kicker}</p>
        <h1>{title}</h1>
        {meta ? <p className="studio-meta">{meta}</p> : null}
      </div>
      {actions ? <div className="studio-top-actions">{actions}</div> : null}
    </header>
  )
}

export function StudioEmpty({
  icon,
  title,
  children,
  action,
}: {
  icon?: ReactNode
  title: ReactNode
  children?: ReactNode
  action?: ReactNode
}) {
  return (
    <section className="studio-empty">
      {icon}
      <h1>{title}</h1>
      {children}
      {action}
    </section>
  )
}
