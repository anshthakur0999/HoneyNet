"use client"

import { useEffect, useState } from 'react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { api, AttackEvent } from '@/lib/api'
import { cn, formatDate, getAttackTypeColor } from '@/lib/utils'
import {
  Search,
  ChevronLeft,
  ChevronRight,
  Filter,
  Download,
  Globe,
  Terminal,
  Key,
  AlertTriangle
} from 'lucide-react'

export default function AttacksPage() {
  const [attacks, setAttacks] = useState<AttackEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [searchIp, setSearchIp] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const pageSize = 25

  const fetchAttacks = async (searchFilter: string) => {
    setLoading(true)
    try {
      const params: any = { page, page_size: pageSize }
      if (searchFilter) params.source_ip = searchFilter
      
      const data = await api.getAttacks(params)
      setAttacks(data.attacks)
      setTotal(data.total)
    } catch (error) {
      console.error('Failed to fetch attacks:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchAttacks(appliedSearch)
  }, [page, appliedSearch])

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
    setAppliedSearch(searchIp)
  }

  const handleClearFilter = () => {
    setSearchIp('')
    setAppliedSearch('')
    setPage(1)
  }

  const totalPages = Math.ceil(total / pageSize)

  const handleExport = async () => {
    try {
      // Fetch attacks in batches (API max is 500 per page)
      const allAttacks: AttackEvent[] = []
      let currentPage = 1
      const batchSize = 500
      let hasMore = true
      
      while (hasMore) {
        const data = await api.getAttacks({ page: currentPage, page_size: batchSize })
        allAttacks.push(...data.attacks)
        hasMore = allAttacks.length < data.total && data.attacks.length === batchSize
        currentPage++
        // Safety limit to prevent infinite loops
        if (currentPage > 20) break
      }
      
      const exportData = allAttacks
      
      // Create CSV content
      const headers = ['ID', 'Timestamp', 'Source IP', 'Honeypot', 'Type', 'Attack Type', 'Protocol', 'Username', 'Password', 'Command', 'Country']
      const rows = exportData.map(attack => [
        attack.id,
        attack.timestamp,
        attack.source_ip,
        attack.honeypot_name || '',
        attack.honeypot_type || '',
        attack.attack_type,
        attack.protocol || '',
        attack.credentials?.username || '',
        attack.credentials?.password || '',
        attack.command || '',
        attack.geo_location?.country || ''
      ])
      
      const csvContent = [
        headers.join(','),
        ...rows.map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(','))
      ].join('\n')
      
      // Download file
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
      const link = document.createElement('a')
      const url = URL.createObjectURL(blob)
      link.setAttribute('href', url)
      link.setAttribute('download', `attack_logs_${new Date().toISOString().split('T')[0]}.csv`)
      link.style.visibility = 'hidden'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    } catch (error) {
      console.error('Failed to export attacks:', error)
      alert('Failed to export attacks. Please try again.')
    }
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      
      <main className="flex-1 ml-64">
        <Header 
          title="Attack Logs" 
          description="Browse and analyze captured attack events"
        />
        
        <div className="p-6">
          {/* Filters */}
          <Card className="mb-6">
            <CardContent className="p-4">
              <form onSubmit={handleSearch} className="flex gap-4">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
                  <Input
                    placeholder="Search by IP address..."
                    value={searchIp}
                    onChange={(e) => setSearchIp(e.target.value)}
                    className="pl-9"
                  />
                </div>
                <Button type="submit" variant="secondary">
                  <Filter className="h-4 w-4 mr-2" />
                  Filter
                </Button>
                {appliedSearch && (
                  <Button type="button" variant="outline" onClick={handleClearFilter}>
                    Clear
                  </Button>
                )}
                <Button type="button" variant="outline" onClick={handleExport}>
                  <Download className="h-4 w-4 mr-2" />
                  Export
                </Button>
              </form>
            </CardContent>
          </Card>

          {/* Results summary */}
          <div className="flex items-center justify-between mb-4">
            <p className="text-sm text-gray-400">
              Showing {attacks.length} of {total.toLocaleString()} attacks
            </p>
          </div>

          {/* Attack Table */}
          <Card>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                      Source
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                      Target
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                      Type
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                      Details
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                      Timestamp
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {loading ? (
                    [...Array(10)].map((_, i) => (
                      <tr key={i}>
                        <td colSpan={5} className="px-4 py-4">
                          <div className="h-8 bg-white/5 rounded animate-pulse" />
                        </td>
                      </tr>
                    ))
                  ) : attacks.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-12 text-center">
                        <AlertTriangle className="h-12 w-12 mx-auto text-gray-600 mb-3" />
                        <p className="text-gray-400">No attacks found</p>
                      </td>
                    </tr>
                  ) : (
                    attacks.map((attack) => (
                      <tr key={attack.id} className="hover:bg-white/5 transition-colors">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-2">
                            <Globe className="h-4 w-4 text-gray-500" />
                            <span className="font-mono text-sm text-white">
                              {attack.source_ip}
                            </span>
                          </div>
                          {attack.geo_location?.country && (
                            <p className="text-xs text-gray-500 mt-1">
                              {attack.geo_location.country}
                            </p>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          <p className="text-sm text-white">
                            {attack.honeypot_name || 'Unknown'}
                          </p>
                          <Badge variant="secondary" className="mt-1 text-[10px]">
                            {attack.protocol?.toUpperCase() || attack.honeypot_type?.toUpperCase()}
                          </Badge>
                        </td>
                        <td className="px-4 py-3">
                          <span className={cn(
                            "text-sm font-medium",
                            getAttackTypeColor(attack.attack_type)
                          )}>
                            {attack.attack_type.replace(/_/g, ' ')}
                          </span>
                        </td>
                        <td className="px-4 py-3 max-w-xs">
                          {attack.credentials && (
                            <div className="flex items-center gap-1 text-xs">
                              <Key className="h-3 w-3 text-orange-400" />
                              <span className="font-mono text-gray-300 truncate">
                                {attack.credentials.username}:{attack.credentials.password}
                              </span>
                            </div>
                          )}
                          {attack.command && (
                            <div className="flex items-center gap-1 text-xs mt-1">
                              <Terminal className="h-3 w-3 text-cyan-400" />
                              <span className="font-mono text-gray-300 truncate">
                                {attack.command}
                              </span>
                            </div>
                          )}
                          {!attack.credentials && !attack.command && (
                            <span className="text-xs text-gray-500">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-400">
                          {formatDate(attack.timestamp)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between px-4 py-3 border-t border-white/10">
                <p className="text-sm text-gray-400">
                  Page {page} of {totalPages}
                </p>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage(p => Math.max(1, p - 1))}
                    disabled={page === 1}
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                    disabled={page === totalPages}
                  >
                    <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            )}
          </Card>
        </div>
      </main>
    </div>
  )
}

