"use client"

import { useEffect, useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { Button } from '@/components/ui/button'
import { HoneypotCard } from '@/components/honeypots/HoneypotCard'
import { DeployHoneypotModal } from '@/components/honeypots/DeployHoneypotModal'
import { api, Honeypot } from '@/lib/api'
import { Plus, Server } from 'lucide-react'

export default function HoneypotsPage() {
  const [honeypots, setHoneypots] = useState<Honeypot[]>([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)

  const fetchHoneypots = async () => {
    try {
      const data = await api.getHoneypots()
      setHoneypots(data.honeypots)
    } catch (error) {
      console.error('Failed to fetch honeypots:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchHoneypots()
    
    // Refresh every 10 seconds
    const interval = setInterval(fetchHoneypots, 10000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      
      <main className="flex-1 ml-64">
        <Header 
          title="Honeypots" 
          description="Manage your IoT honeypot deployments"
        />
        
        <div className="p-6">
          {/* Actions */}
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2 text-gray-400">
              <Server className="h-5 w-5" />
              <span>{honeypots.length} honeypots deployed</span>
            </div>
            <Button variant="cyber" onClick={() => setModalOpen(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Deploy Honeypot
            </Button>
          </div>
          
          {/* Honeypot Grid */}
          {loading ? (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {[...Array(6)].map((_, i) => (
                <div 
                  key={i} 
                  className="h-64 bg-white/5 rounded-xl animate-pulse"
                />
              ))}
            </div>
          ) : honeypots.length === 0 ? (
            <div className="text-center py-16">
              <Server className="h-16 w-16 mx-auto text-gray-600 mb-4" />
              <h3 className="text-xl font-semibold text-white mb-2">
                No Honeypots Deployed
              </h3>
              <p className="text-gray-400 mb-6">
                Deploy your first honeypot to start capturing attacker behavior
              </p>
              <Button variant="cyber" onClick={() => setModalOpen(true)}>
                <Plus className="h-4 w-4 mr-2" />
                Deploy Your First Honeypot
              </Button>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {honeypots.map((honeypot) => (
                <HoneypotCard
                  key={honeypot.id}
                  honeypot={honeypot}
                  onUpdate={fetchHoneypots}
                />
              ))}
            </div>
          )}
        </div>

        {/* Deploy Modal */}
        <DeployHoneypotModal
          open={modalOpen}
          onClose={() => setModalOpen(false)}
          onSuccess={fetchHoneypots}
        />
      </main>
    </div>
  )
}

