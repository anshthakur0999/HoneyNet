"use client"

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import {
  LayoutDashboard,
  Server,
  AlertTriangle,
  BarChart3,
  Shield,
  Activity,
  ChevronRight
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard, description: 'Overview & stats' },
  { name: 'Honeypots', href: '/honeypots', icon: Server, description: 'Manage traps' },
  { name: 'Attack Logs', href: '/attacks', icon: AlertTriangle, description: 'View incidents' },
  { name: 'Analytics', href: '/analytics', icon: BarChart3, description: 'Insights & trends' },
]

export function Sidebar() {
  const pathname = usePathname()

  return (
    <aside className="fixed left-0 top-0 z-40 h-screen w-64 border-r border-white/10 bg-gradient-to-b from-gray-900/95 to-black/95 backdrop-blur-xl">
      {/* Logo */}
      <div className="flex h-16 items-center gap-3 border-b border-white/10 px-5">
        <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 via-purple-600 to-indigo-600 shadow-lg shadow-purple-500/25">
          <Shield className="h-5 w-5 text-white" />
          <div className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-emerald-400 border-2 border-gray-900 animate-pulse" />
        </div>
        <div>
          <h1 className="font-bold text-white tracking-tight">HoneyNet</h1>
          <p className="text-[10px] text-gray-500 uppercase tracking-widest">Security Lab</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex flex-col gap-1 p-3">
        <p className="px-3 py-2 text-[10px] font-semibold text-gray-500 uppercase tracking-wider">Menu</p>
        {navigation.map((item) => {
          const isActive = pathname === item.href
          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                "group flex items-center gap-3 rounded-xl px-3 py-2.5 transition-all duration-200",
                isActive
                  ? "bg-gradient-to-r from-purple-500/20 to-indigo-500/20 text-white shadow-lg shadow-purple-500/10"
                  : "text-gray-400 hover:bg-white/5 hover:text-white"
              )}
            >
              <div className={cn(
                "flex h-9 w-9 items-center justify-center rounded-lg transition-all",
                isActive 
                  ? "bg-gradient-to-br from-purple-500 to-indigo-600 shadow-md shadow-purple-500/30" 
                  : "bg-white/5 group-hover:bg-white/10"
              )}>
                <item.icon className={cn("h-4 w-4", isActive ? "text-white" : "text-gray-400 group-hover:text-white")} />
              </div>
              <div className="flex-1">
                <p className={cn("text-sm font-medium", isActive ? "text-white" : "")}>{item.name}</p>
                <p className="text-[10px] text-gray-500">{item.description}</p>
              </div>
              {isActive && <ChevronRight className="h-4 w-4 text-purple-400" />}
            </Link>
          )
        })}
      </nav>

      {/* Status indicator */}
      <div className="absolute bottom-0 left-0 right-0 p-4">
        <div className="flex items-center gap-3 rounded-xl bg-gradient-to-r from-emerald-500/10 to-teal-500/10 border border-emerald-500/20 px-4 py-3">
          <div className="relative">
            <Activity className="h-5 w-5 text-emerald-400" />
            <span className="absolute -right-0.5 -top-0.5 flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
          </div>
          <div className="flex-1">
            <p className="text-xs font-semibold text-emerald-400">System Online</p>
            <p className="text-[10px] text-gray-500">All systems operational</p>
          </div>
        </div>
      </div>
    </aside>
  )
}

