import { Workspace } from './Workspace'
import { Pricing } from './features/public/Pricing'

export default function App() {
  return /^\/pricing\/?$/.test(location.pathname) ? <Pricing /> : <Workspace />
}
