import type { ReactNode } from 'react'
import { Sidebar } from './Sidebar'
import './layout.css'

export function AppShell({ topbar, children, footer }: { topbar: ReactNode; children: ReactNode; footer: ReactNode }) {
  return <div className="rechner-shell"><Sidebar /><div className="rechner-body">
    {topbar}<main className="rechner-main">{children}</main>{footer}
  </div></div>
}
