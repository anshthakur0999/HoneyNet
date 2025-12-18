"use client"

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'

interface TopAttackTypesProps {
  data: { type: string; count: number }[] | null
  loading?: boolean
  className?: string
}

const TYPE_COLORS = [
  'bg-purple-500',
  'bg-blue-500',
  'bg-cyan-500',
  'bg-emerald-500',
  'bg-orange-500',
]

export function TopAttackTypes({ data, loading, className }: TopAttackTypesProps) {
  const maxCount = data && data.length > 0 ? Math.max(...data.map(d => d.count)) : 0

  return (
    <Card className={className}>
      <CardHeader>
        <CardTitle className="text-lg font-semibold">
          Top Attack Types
        </CardTitle>
      </CardHeader>
      <CardContent>
        {loading || !data ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-8 bg-white/5 rounded animate-pulse" />
            ))}
          </div>
        ) : data.length === 0 ? (
          <p className="text-center text-gray-400 py-8">No data available</p>
        ) : (
          <div className="space-y-4">
            {data.slice(0, 5).map((item, index) => (
              <div key={item.type}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm text-gray-300">
                    {item.type.replace(/_/g, ' ')}
                  </span>
                  <span className="text-sm font-mono text-gray-400">
                    {item.count.toLocaleString('en-US')}
                  </span>
                </div>
                <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                  <div
                    className={cn(
                      "h-full rounded-full transition-all duration-500",
                      TYPE_COLORS[index % TYPE_COLORS.length]
                    )}
                    style={{
                      width: `${(item.count / maxCount) * 100}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

