import { useState } from 'react'
import { Pause, Play, Baby, Heart, ScanLine } from 'lucide-react'
import { useScene, type SceneName } from './useScene'
import './illustration.css'

const views = [
  { name: 'maternity', label: 'Mother & baby', short: 'Mother', icon: Heart },
  { name: 'ultrasound', label: '3D ultrasound', short: '3D ultrasound', icon: ScanLine },
  { name: 'nursery', label: 'Baby close-up', short: 'Baby', icon: Baby },
] as const

type Motion = ReturnType<typeof useScene>

export function Film({ scene, motion, className }: { scene: SceneName; motion: Motion; className: string }) {
  const shots = views.some((view) => view.name === scene) ? views.map((view) => view.name) : [scene]
  return (
    <div
      ref={motion.host}
      className={className + ' film' + (motion.moving ? ' playing' : '')}
      aria-hidden="true"
    >
      {shots.map((name) => (
        <div key={name} className={'shot ' + name + (name === scene ? ' selected' : '')}>
          <img alt="" src={`/static/${name}.webp`} />
          <video
            poster={`/static/${name}.webp`}
            muted
            playsInline
            loop
            preload="none"
            disablePictureInPicture
            data-active={name === scene}
            hidden={motion.failed && name === scene}
          />
        </div>
      ))}
      <canvas hidden={scene === 'ultrasound'} ref={motion.canvas} />
    </div>
  )
}

export function MotionButton({ motion, className }: { motion: Motion; className: string }) {
  if (motion.failed) return null
  const label = motion.paused ? 'Play animation' : 'Pause animation'
  return (
    <button type="button" className={className} aria-label={label} title={label} onClick={motion.toggle}>
      {motion.paused ? <Play /> : <Pause />}
    </button>
  )
}

export function Illustration({ submitting }: { submitting: boolean }) {
  const [scene, choose] = useState<(typeof views)[number]['name']>('maternity')
  const motion = useScene(scene, submitting)
  return (
    <>
      <Film scene={scene} motion={motion} className="art" />
      <div className="art-controls">
        <div className="scene-picker" role="group" aria-label="Sample footage">
          {views.map(({ name, label, short, icon: Icon }) => (
            <button
              key={name}
              type="button"
              className={'view-control show-' + name}
              onClick={() => choose(name)}
              title={label}
              aria-label={label}
              aria-pressed={name === scene}
            >
              <Icon />
              <span>{short}</span>
            </button>
          ))}
        </div>
        <MotionButton motion={motion} className="motion-control" />
      </div>
      {scene === 'ultrasound' && <div className="scan-caption">Sample 3D ultrasound</div>}
    </>
  )
}
