import type { ReactNode } from 'react'
import { Film, MotionButton } from './illustration'
import { useScene } from './useScene'
import type { Role } from './auth'
import './workspaceBanner.css'

export function WorkspaceBanner({
  role,
  children,
  suspended = false,
}: {
  role: Role
  children: ReactNode
  suspended?: boolean
}) {
  const scene = role === 'doctor' ? 'doctor-scene' : 'admin-scene'
  const motion = useScene(scene, suspended)
  return (
    <div className={'workspace-banner ' + role + (motion.moving ? ' is-playing' : '')}>
      <Film scene={scene} motion={motion} className="banner-sky" />
      {children}
      <MotionButton motion={motion} className="animation-switch" />
    </div>
  )
}
