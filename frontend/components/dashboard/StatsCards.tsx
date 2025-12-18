"use client"

import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import {
  Server,
  AlertTriangle,
  Users,
  TrendingUp,
  TrendingDown,
  Shield
} from 'lucide-react'

interface StatCardProps {
  title: string
  value: string | number
  change?: number
  icon: React.ElementType
  iconColor: string
  bgColor: string
}

function StatCard({ title, value, change, icon: Icon, iconColor, bgColor }: StatCardProps) {
  return (
    <Card className="overflow-hidden">
      <CardContent className="p-6">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-medium text-gray-400">{title}</p>
            <p className="mt-2 text-3xl font-bold text-white">{typeof value === 'number' ? value.toLocaleString('en-US') : value}</p>
            {change !== undefined && (
              <div className={cn(
                "mt-2 flex items-center gap-1 text-sm",
                change >= 0 ? "text-emerald-400" : "text-red-400"
              )}>
                {change >= 0 ? (
                  <TrendingUp className="h-4 w-4" />
                ) : (
                  <TrendingDown className="h-4 w-4" />
                )}
                <span>{Math.abs(change)}% from yesterday</span>
              </div>
            )}
          </div>
          <div className={cn(
            "flex h-12 w-12 items-center justify-center rounded-lg",
            bgColor
          )}>
            <Icon className={cn("h-6 w-6", iconColor)} />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

interface StatsCardsProps {
  stats: {
    active_honeypots: number
    total_attacks_today: number
    total_attacks_week: number
    total_attacks_all: number
    unique_attackers_today: number
    unique_attackers_all: number
  } | null
  loading?: boolean
}

export function StatsCards({ stats, loading }: StatsCardsProps) {
  if (loading || !stats) {
    return (
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {[...Array(4)].map((_, i) => (
          <Card key={i} className="overflow-hidden animate-pulse">
            <CardContent className="p-6">
              <div className="h-20 bg-white/5 rounded" />
            </CardContent>
          </Card>
        ))}
      </div>
    )
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      <StatCard
        title="Active Honeypots"
        value={stats.active_honeypots}
        icon={Server}
        iconColor="text-emerald-400"
        bgColor="bg-emerald-500/20"
      />
      <StatCard
        title="Attacks Today"
        value={stats.total_attacks_today}
        icon={AlertTriangle}
        iconColor="text-orange-400"
        bgColor="bg-orange-500/20"
      />
      <StatCard
        title="Unique Attackers"
        value={stats.unique_attackers_today}
        icon={Users}
        iconColor="text-purple-400"
        bgColor="bg-purple-500/20"
      />
      <StatCard
        title="Total Attacks"
        value={stats.total_attacks_all}
        icon={Shield}
        iconColor="text-blue-400"
        bgColor="bg-blue-500/20"
      />
    </div>
  )
}

