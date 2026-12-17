import { useEffect } from 'react'
import { pageView } from './analytics'
import { Workspace } from './Workspace'
import { Pricing } from './features/public/Pricing'

export default function App() {
  useEffect(() => {
    pageView()
    document.addEventListener('visibilitychange', pageView)
    return () => document.removeEventListener('visibilitychange', pageView)
  }, [])
  return /^\/pricing\/?$/.test(location.pathname) ? <Pricing /> : <Workspace />
}
