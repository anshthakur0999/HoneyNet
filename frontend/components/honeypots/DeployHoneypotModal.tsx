"use client"

import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@/lib/api'
import { X, Server, Wifi, Camera, MessageSquare, Router, Database, HardDrive, Search } from 'lucide-react'
import { cn } from '@/lib/utils'

const HONEYPOT_TYPES = [
  {
    id: 'telnet',
    name: 'Telnet',
    description: 'Simulates vulnerable IoT routers',
    icon: Wifi,
    defaultPort: 23,
    color: 'from-purple-600 to-purple-800',
  },
  {
    id: 'ssh',
    name: 'SSH',
    description: 'Captures brute-force attacks',
    icon: Server,
    defaultPort: 22,
    color: 'from-cyan-600 to-cyan-800',
  },
  {
    id: 'http_camera',
    name: 'IP Camera',
    description: 'Fake camera web interface',
    icon: Camera,
    defaultPort: 8080,
    color: 'from-orange-600 to-orange-800',
  },
  {
    id: 'mqtt',
    name: 'MQTT',
    description: 'IoT message broker honeypot',
    icon: MessageSquare,
    defaultPort: 1883,
    color: 'from-green-600 to-green-800',
  },
  {
    id: 'ftp',
    name: 'FTP',
    description: 'File transfer server honeypot',
    icon: HardDrive,
    defaultPort: 21,
    color: 'from-blue-600 to-blue-800',
  },
  {
    id: 'http_router',
    name: 'Router Admin',
    description: 'Fake router admin panel',
    icon: Router,
    defaultPort: 8081,
    color: 'from-red-600 to-red-800',
  },
  {
    id: 'mysql',
    name: 'MySQL',
    description: 'Database server honeypot',
    icon: Database,
    defaultPort: 3306,
    color: 'from-yellow-600 to-yellow-800',
  },
  {
    id: 'redis',
    name: 'Redis',
    description: 'Cache server honeypot',
    icon: Database,
    defaultPort: 6380,
    color: 'from-rose-600 to-rose-800',
  },
  {
    id: 'elasticsearch',
    name: 'Elasticsearch',
    description: 'Search engine honeypot',
    icon: Search,
    defaultPort: 9200,
    color: 'from-teal-600 to-teal-800',
  },
]

interface DeployHoneypotModalProps {
  open: boolean
  onClose: () => void
  onSuccess: () => void
}

export function DeployHoneypotModal({ open, onClose, onSuccess }: DeployHoneypotModalProps) {
  const [selectedType, setSelectedType] = useState<string | null>(null)
  const [name, setName] = useState('')
  const [port, setPort] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const selectedTypeInfo = HONEYPOT_TYPES.find(t => t.id === selectedType)

  // Reset form when modal closes
  useEffect(() => {
    if (!open) {
      setSelectedType(null)
      setName('')
      setPort('')
      setError(null)
    }
  }, [open])

  const handleSelectType = (typeId: string) => {
    setSelectedType(typeId)
    const typeInfo = HONEYPOT_TYPES.find(t => t.id === typeId)
    if (typeInfo) {
      setPort(String(typeInfo.defaultPort))
      setName(`${typeInfo.name}-${Date.now().toString(36).slice(-4)}`)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedType || !name || !port) return

    setLoading(true)
    setError(null)

    try {
      await api.createHoneypot({
        name,
        type: selectedType,
        port: parseInt(port),
      })
      onSuccess()
      handleClose()
    } catch (err: any) {
      setError(err.message || 'Failed to create honeypot')
    } finally {
      setLoading(false)
    }
  }

  const handleClose = () => {
    setSelectedType(null)
    setName('')
    setPort('')
    setError(null)
    onClose()
  }

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div 
        className="absolute inset-0 bg-black/80 backdrop-blur-sm"
        onClick={handleClose}
      />
      
      {/* Modal */}
      <Card className="relative z-10 w-full max-w-2xl mx-4 max-h-[90vh] overflow-y-auto">
        <CardHeader className="flex flex-row items-center justify-between border-b border-white/10">
          <CardTitle>Deploy New Honeypot</CardTitle>
          <Button variant="ghost" size="icon" onClick={handleClose}>
            <X className="h-5 w-5" />
          </Button>
        </CardHeader>
        
        <CardContent className="p-6">
          {/* Step 1: Select Type */}
          <div className="mb-6">
            <h3 className="text-sm font-medium text-gray-400 mb-3">
              1. Select Honeypot Type
            </h3>
            <div className="grid grid-cols-2 gap-3">
              {HONEYPOT_TYPES.map((type) => (
                <button
                  key={type.id}
                  onClick={() => handleSelectType(type.id)}
                  className={cn(
                    "flex items-center gap-3 p-4 rounded-lg border text-left transition-all",
                    selectedType === type.id
                      ? "border-purple-500 bg-purple-500/10"
                      : "border-white/10 bg-white/5 hover:border-white/20"
                  )}
                >
                  <div className={cn(
                    "flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br",
                    type.color
                  )}>
                    <type.icon className="h-5 w-5 text-white" />
                  </div>
                  <div>
                    <p className="font-medium text-white">{type.name}</p>
                    <p className="text-xs text-gray-400">{type.description}</p>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Step 2: Configure */}
          {selectedType && (
            <form onSubmit={handleSubmit}>
              <h3 className="text-sm font-medium text-gray-400 mb-3">
                2. Configure Honeypot
              </h3>
              
              <div className="space-y-4">
                <div>
                  <label htmlFor="honeypot-name" className="text-sm text-gray-400 block mb-1.5">
                    Name
                  </label>
                  <Input
                    id="honeypot-name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Enter honeypot name"
                    required
                  />
                </div>

                <div>
                  <label htmlFor="honeypot-port" className="text-sm text-gray-400 block mb-1.5">
                    Port
                  </label>
                  <Input
                    id="honeypot-port"
                    type="number"
                    value={port}
                    onChange={(e) => setPort(e.target.value)}
                    placeholder="Enter port number"
                    min={1}
                    max={65535}
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Default: {selectedTypeInfo?.defaultPort}
                  </p>
                </div>

                {error && (
                  <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                    {error}
                  </div>
                )}

                <div className="flex justify-end gap-3 pt-4">
                  <Button type="button" variant="ghost" onClick={handleClose}>
                    Cancel
                  </Button>
                  <Button type="submit" variant="cyber" disabled={loading}>
                    {loading ? 'Deploying...' : 'Deploy Honeypot'}
                  </Button>
                </div>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

