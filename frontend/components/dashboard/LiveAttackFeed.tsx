"use client"

import { useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { cn, formatRelativeTime, getAttackTypeColor } from '@/lib/utils'
import { api, AttackEvent } from '@/lib/api'
import { Activity, Globe, Terminal, Key, Wifi } from 'lucide-react'

function getAttackIcon(type: string) {
  const lowerType = type.toLowerCase()
  if (lowerType.includes('login') || lowerType.includes('auth')) return Key
  if (lowerType.includes('command') || lowerType.includes('exec')) return Terminal
  if (lowerType.includes('scan')) return Wifi
  return Globe
}

function getProtocolBadge(protocol: string | null) {
  if (!protocol) return null
  
  const variants: Record<string, "purple" | "cyan" | "info" | "warning"> = {
    telnet: "purple",
    ssh: "cyan",
    http: "info",
    mqtt: "warning",
  }
  
  return (
    <Badge variant={variants[protocol.toLowerCase()] || "secondary"} className="text-[10px]">
      {protocol.toUpperCase()}
    </Badge>
  )
}

interface LiveAttackFeedProps {
  limit?: number
  className?: string
}

export function LiveAttackFeed({ limit = 10, className }: LiveAttackFeedProps) {
  const [attacks, setAttacks] = useState<AttackEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [newAttackId, setNewAttackId] = useState<number | null>(null)

  useEffect(() => {
    const fetchAttacks = async () => {
      try {
        const data = await api.getRecentAttacks(limit)
        setAttacks(data)
      } catch (error) {
        console.error('Failed to fetch attacks:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchAttacks()
    
    // Poll for new attacks every 5 seconds
    const interval = setInterval(fetchAttacks, 5000)
    return () => clearInterval(interval)
  }, [limit])

  // Highlight new attacks
  useEffect(() => {
    if (attacks.length > 0 && attacks[0].id !== newAttackId) {
      setNewAttackId(attacks[0].id)
      setTimeout(() => setNewAttackId(null), 3000)
    }
  }, [attacks])

  return (
    <Card className={className}>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-lg font-semibold flex items-center gap-2">
          <Activity className="h-5 w-5 text-red-400 animate-pulse" />
          Live Attack Feed
        </CardTitle>
        <Badge variant="danger" className="animate-pulse">
          LIVE
        </Badge>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-16 bg-white/5 rounded-lg animate-pulse" />
            ))}
          </div>
        ) : attacks.length === 0 ? (
          <div className="text-center py-8 text-gray-400">
            <Globe className="h-12 w-12 mx-auto mb-3 opacity-50" />
            <p>No attacks detected yet</p>
            <p className="text-sm">Deploy honeypots to start collecting data</p>
          </div>
        ) : (
          <div className="space-y-2 max-h-[400px] overflow-y-auto pr-2">
            {attacks.map((attack) => {
              const Icon = getAttackIcon(attack.attack_type)
              const isNew = attack.id === newAttackId
              
              return (
                <div
                  key={attack.id}
                  className={cn(
                    "flex items-start gap-3 rounded-lg border border-white/5 bg-white/5 p-3 transition-all",
                    isNew && "border-red-500/50 bg-red-500/10 attack-new"
                  )}
                >
                  <div className={cn(
                    "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
                    isNew ? "bg-red-500/20" : "bg-white/10"
                  )}>
                    <Icon className={cn(
                      "h-4 w-4",
                      getAttackTypeColor(attack.attack_type)
                    )} />
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-mono text-sm text-white">
                        {attack.source_ip}
                      </span>
                      {getProtocolBadge(attack.protocol)}
                      <span className="text-xs text-gray-500">
                        → {attack.honeypot_name || 'Unknown'}
                      </span>
                    </div>
                    
                    <p className={cn(
                      "text-sm mt-1",
                      getAttackTypeColor(attack.attack_type)
                    )}>
                      {attack.attack_type.replace(/_/g, ' ')}
                    </p>
                    
                    {attack.credentials && (
                      <p className="text-xs text-gray-400 mt-1 font-mono">
                        {attack.credentials.username}:{attack.credentials.password}
                      </p>
                    )}
                    
                    {attack.command && (
                      <p className="text-xs text-gray-400 mt-1 font-mono truncate">
                        $ {attack.command}
                      </p>
                    )}
                  </div>
                  
                  <span className="text-xs text-gray-500 shrink-0">
                    {formatRelativeTime(attack.timestamp)}
                  </span>
                </div>
              )
            })}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

