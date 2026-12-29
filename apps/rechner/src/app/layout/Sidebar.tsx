import { CalendarCheck, Scale, Wallet } from 'lucide-react'
import { NavLink } from 'react-router-dom'

const modules = [
  { to: '/jahresende', label: 'Jahresendrechner', Icon: CalendarCheck },
  { to: '/rechtsform', label: 'Finanzrechner / Rechtsform', Icon: Scale },
  { to: '/fixkosten', label: 'Fixkosten / Break-Even', Icon: Wallet },
]

export function Sidebar() {
  return <aside className="nav-sidebar rechner-sidebar no-print">
    <strong className="rechner-brand">Steuer-Rechner</strong>
    <nav aria-label="Rechner">
      {modules.map(({ to, label, Icon }) => <NavLink key={to} to={to} title={label} aria-label={label}
        className={({ isActive }) => `rechner-nav-link${isActive ? ' active' : ''}`}>
        <Icon size={18} aria-hidden /><span>{label}</span>
      </NavLink>)}
    </nav>
  </aside>
}
