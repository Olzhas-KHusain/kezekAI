import { Workspace } from './Workspace'
import { PublicBooking } from './features/public/PublicBooking'

export default function App() {
  const slug = window.location.pathname.match(/^\/book\/([^/]+)/)?.[1]
  return slug ? <PublicBooking slug={decodeURIComponent(slug)} /> : <Workspace />
}
