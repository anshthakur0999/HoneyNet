"use client"

import { useState } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn, getStatusColor } from '@/lib/utils'
import { api, Honeypot } from '@/lib/api'
import {
  Server,
  Play,
  Square,
  Trash2,
  MoreVertical,
  Wifi,
  Globe,
  Camera,
  MessageSquare,
  AlertTriangle,
  Router,
  Database,
  HardDrive,
  Search
} from 'lucide-react'

const TYPE_ICONS: Record<string, React.ElementType> = {
  telnet: Wifi,
  ssh: Server,
  http_camera: Camera,
  mqtt: MessageSquare,
  ftp: HardDrive,
  http_router: Router,
  mysql: Database,
  redis: Database,
  elasticsearch: Search,
}

const TYPE_COLORS: Record<string, string> = {
  telnet: 'from-purple-600 to-purple-800',
  ssh: 'from-cyan-600 to-cyan-800',
  http_camera: 'from-orange-600 to-orange-800',
  mqtt: 'from-green-600 to-green-800',
  ftp: 'from-blue-600 to-blue-800',
  http_router: 'from-red-600 to-red-800',
  mysql: 'from-yellow-600 to-yellow-800',
  redis: 'from-rose-600 to-rose-800',
  elasticsearch: 'from-teal-600 to-teal-800',
}

interface HoneypotCardProps {
  honeypot: Honeypot
  onUpdate: () => void
}

export function HoneypotCard({ honeypot, onUpdate }: HoneypotCardProps) {
  const [loading, setLoading] = useState(false)
  
  const Icon = TYPE_ICONS[honeypot.type] || Globe
  const gradientClass = TYPE_COLORS[honeypot.type] || 'from-gray-600 to-gray-800'
  
  const isRunning = honeypot.status === 'running'
  const isStopped = honeypot.status === 'stopped'
  const isTransitioning = honeypot.status === 'starting' || honeypot.status === 'stopping'

  const handleStart = async () => {
    setLoading(true)
    try {
      await api.startHoneypot(honeypot.id)
      onUpdate()
    } catch (error) {
      console.error('Failed to start honeypot:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleStop = async () => {
    setLoading(true)
    try {
      await api.stopHoneypot(honeypot.id)
      onUpdate()
    } catch (error) {
      console.error('Failed to stop honeypot:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!confirm(`Delete honeypot "${honeypot.name}"?`)) return
    
    setLoading(true)
    try {
      await api.deleteHoneypot(honeypot.id)
      onUpdate()
    } catch (error) {
      console.error('Failed to delete honeypot:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card className="overflow-hidden group hover:border-purple-500/30 transition-all">
      {/* Gradient header */}
      <div className={cn(
        "h-2 bg-gradient-to-r",
        gradientClass
      )} />
      
      <CardContent className="p-5">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className={cn(
              "flex h-12 w-12 items-center justify-center rounded-lg bg-gradient-to-br",
              gradientClass
            )}>
              <Icon className="h-6 w-6 text-white" />
            </div>
            <div>
              <h3 className="font-semibold text-white">{honeypot.name}</h3>
              <p className="text-sm text-gray-400">
                Port {honeypot.port} • {honeypot.type.replace('_', ' ').toUpperCase()}
              </p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            {/* Status badge */}
            <Badge 
              variant={isRunning ? 'success' : honeypot.status === 'error' ? 'danger' : 'secondary'}
              className="capitalize"
            >
              <span className={cn(
                "w-2 h-2 rounded-full mr-1.5",
                isRunning && "bg-emerald-400 animate-pulse",
                honeypot.status === 'error' && "bg-red-400",
                isStopped && "bg-gray-400"
              )} />
              {honeypot.status}
            </Badge>
          </div>
        </div>

        {/* Stats */}
        <div className="mt-4 grid grid-cols-2 gap-4">
          <div className="rounded-lg bg-white/5 p-3">
            <p className="text-xs text-gray-400">Attacks Received</p>
            <p className="text-xl font-bold text-white">
              {honeypot.attack_count.toLocaleString()}
            </p>
          </div>
          <div className="rounded-lg bg-white/5 p-3">
            <p className="text-xs text-gray-400">IP Address</p>
            <p className="text-sm font-mono text-white truncate">
              {honeypot.ip_address || '—'}
            </p>
          </div>
        </div>

        {/* Actions */}
        <div className="mt-4 flex items-center gap-2">
          {isRunning ? (
            <Button
              variant="outline"
              size="sm"
              className="flex-1"
              onClick={handleStop}
              disabled={loading || isTransitioning}
            >
              <Square className="h-4 w-4 mr-2" />
              Stop
            </Button>
          ) : (
            <Button
              variant="cyber"
              size="sm"
              className="flex-1"
              onClick={handleStart}
              disabled={loading || isTransitioning}
            >
              <Play className="h-4 w-4 mr-2" />
              Start
            </Button>
          )}
          
          <Button
            variant="ghost"
            size="icon"
            className="text-red-400 hover:text-red-300 hover:bg-red-500/20"
            onClick={handleDelete}
            disabled={loading || isRunning}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

