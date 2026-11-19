import {
  AlertTriangle, BookOpenCheck, Calculator, CalendarCheck, CalendarDays, Circle, ClipboardList, Coffee,
  FileBarChart, FileSignature, FileText, GraduationCap, Handshake, LayoutDashboard, Library, Mail, Package,
  Settings2, ShieldCheck, SlidersHorizontal, Trophy, UserRound, Users, Wallet,
} from 'lucide-react'

// Icon names stored on Menu.icon in the backend. Add new ones here.
const ICONS = {
  AlertTriangle, BookOpenCheck, Calculator, CalendarCheck, CalendarDays, ClipboardList, Coffee,
  FileBarChart, FileSignature, FileText, GraduationCap, Handshake, LayoutDashboard, Library, Mail, Package,
  Settings2, ShieldCheck, SlidersHorizontal, Trophy, UserRound, Users, Wallet,
}

export default function MenuIcon({ name, className }) {
  const Icon = ICONS[name] || Circle
  return <Icon className={className} />
}
