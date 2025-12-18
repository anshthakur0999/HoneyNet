"use client"

import { useEffect, useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { StatsCards } from '@/components/dashboard/StatsCards'
import { LiveAttackFeed } from '@/components/dashboard/LiveAttackFeed'
import { AttackChart } from '@/components/dashboard/AttackChart'
import { TopAttackTypes } from '@/components/dashboard/TopAttackTypes'
import { api, DashboardStats } from '@/lib/api'

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await api.getDashboardStats()
        setStats(data)
      } catch (error) {
        console.error('Failed to fetch dashboard stats:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchStats()
    
    // Refresh stats every 30 seconds
    const interval = setInterval(fetchStats, 30000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      
      <main className="flex-1 ml-64">
        <Header 
          title="Dashboard" 
          description="Real-time IoT honeypot monitoring"
        />
        
        <div className="p-6 space-y-6">
          {/* Stats Cards */}
          <StatsCards stats={stats} loading={loading} />
          
          {/* Main Content Grid */}
          <div className="grid gap-6 lg:grid-cols-3">
            {/* Attack Chart - Takes 2 columns */}
            <AttackChart className="lg:col-span-2" />
            
            {/* Top Attack Types */}
            <TopAttackTypes 
              data={stats?.top_attack_types || null} 
              loading={loading}
            />
          </div>
          
          {/* Live Feed */}
          <LiveAttackFeed limit={15} />
        </div>
      </main>
    </div>
  )
}

